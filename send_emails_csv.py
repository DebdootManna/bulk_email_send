#!/usr/bin/env python3
"""Send emails from company/companies.csv and update status in-place."""

from __future__ import annotations

import csv
import json
import os
import random
import smtplib
import ssl
import time
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path

from templates import TEMPLATE_BY_SHEET

ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "company" / "companies.csv"
HISTORY_PATH = ROOT / "company" / "sent_history.json"
RESUME_PATH = ROOT / "debdootmanna_resume.pdf"


def load_history() -> set[str]:
    if HISTORY_PATH.exists():
        try:
            with HISTORY_PATH.open("r", encoding="utf-8") as f:
                data = json.load(f)
                return set(data)
        except Exception as e:
            _log(f"Error loading history: {e}")
    return set()


def save_history(history: set[str]) -> None:
    try:
        with HISTORY_PATH.open("w", encoding="utf-8") as f:
            json.dump(sorted(list(history)), f, indent=2)
    except Exception as e:
        _log(f"Error saving history: {e}")


DEFAULT_DELAY_MIN_S = 5
DEFAULT_DELAY_MAX_S = 15
DEFAULT_SMTP_TIMEOUT_S = 60
DEFAULT_MAX_EMAILS_PER_RUN = 40
TERMINAL_STATUSES = {"Sent", "Bounced", "N/A", "Invalid", "Failed"}


def _log(msg: str) -> None:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"[{ts}] {msg}", flush=True)


def _get_int_env(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        return int(str(raw).strip())
    except ValueError:
        _log(f"Invalid {name}={raw!r}; using default {default}")
        return default


def sleep_with_heartbeat(total_s: int, beat_s: int = 30) -> None:
    remaining = max(0, int(total_s))
    if remaining == 0:
        return
    _log(f"Waiting {remaining}s before next send...")
    while remaining > 0:
        chunk = min(beat_s, remaining)
        time.sleep(chunk)
        remaining -= chunk
        if remaining > 0:
            _log(f"...{remaining}s remaining")


def build_message(
    sender: str, to_addr: str, subject: str, body: str, resume_path: Path
) -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to_addr
    msg.set_content(body)
    pdf = resume_path.read_bytes()
    msg.add_attachment(
        pdf,
        maintype="application",
        subtype="pdf",
        filename="DebdootManna_Resume.pdf",
    )
    return msg


def send_via_gmail_ssl(
    *,
    sender: str,
    app_password: str,
    msg: EmailMessage,
    ssl_context: ssl.SSLContext,
    timeout_s: int,
) -> None:
    # Fresh connection per message to avoid Gmail dropping idle sessions.
    with smtplib.SMTP_SSL(
        "smtp.gmail.com", 465, context=ssl_context, timeout=timeout_s
    ) as smtp:
        smtp.login(sender, app_password)
        smtp.send_message(msg)


def is_permanent_email_failure(exc: Exception) -> bool:
    text = str(exc).lower()
    permanent_markers = (
        "user unknown",
        "mailbox unavailable",
        "no such user",
        "recipient address rejected",
        "550",
        "551",
        "552",
        "553",
        "554",
        "5.1.1",
        "5.1.0",
    )
    return any(m in text for m in permanent_markers)


def is_sendable_row(row: dict[str, str], do_not_email: set[str]) -> bool:
    status = (row.get("status") or "").strip()
    # CSV supports terminal statuses: Sent/Bounced/N/A/Invalid/Failed.
    # Only truly blank status rows are considered sendable.
    if status in TERMINAL_STATUSES or status != "":
        return False

    category = (row.get("category") or "").strip()
    company = (row.get("company_name") or "").strip()
    to_addr = (row.get("email") or "").strip()

    if not company:
        return False
    if company.strip().lower() == "tonbo imaging":
        return False
    if not to_addr or "@" not in to_addr:
        return False
    if to_addr.strip().lower() in do_not_email:
        return False
    if TEMPLATE_BY_SHEET.get(category) is None:
        return False

    return True


def main() -> None:
    gmail_user = os.environ.get("GMAIL_ADDRESS")
    gmail_pw = os.environ.get("GMAIL_APP_PASSWORD")
    if not gmail_user or not gmail_pw:
        raise SystemExit(
            "Set GMAIL_ADDRESS and GMAIL_APP_PASSWORD in the environment before running."
        )

    if not CSV_PATH.is_file():
        raise SystemExit(f"Missing CSV: {CSV_PATH} (run normalize_company_list.py first)")
    if not RESUME_PATH.is_file():
        raise SystemExit(f"Missing resume: {RESUME_PATH}")

    delay_min_s = _get_int_env("EMAIL_DELAY_MIN", DEFAULT_DELAY_MIN_S)
    delay_max_s = _get_int_env("EMAIL_DELAY_MAX", DEFAULT_DELAY_MAX_S)
    if delay_min_s < 0:
        delay_min_s = 0
    if delay_max_s < delay_min_s:
        delay_max_s = delay_min_s

    smtp_timeout_s = _get_int_env("SMTP_TIMEOUT", DEFAULT_SMTP_TIMEOUT_S)
    if smtp_timeout_s <= 0:
        smtp_timeout_s = DEFAULT_SMTP_TIMEOUT_S

    max_per_run = _get_int_env("MAX_EMAILS_PER_RUN", DEFAULT_MAX_EMAILS_PER_RUN)
    if max_per_run < 1:
        max_per_run = 1

    do_not_email = {
        e.strip().lower()
        for e in os.environ.get("DO_NOT_EMAIL", "").split(",")
        if e.strip()
    }

    ctx = ssl.create_default_context()

    with CSV_PATH.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fieldnames = list(reader.fieldnames or [])

    required = {"category", "company_name", "email", "website", "phone", "status"}
    missing = sorted(required - set(fieldnames))
    if missing:
        raise SystemExit(f"companies.csv missing columns: {missing}")

    remaining_sendable = sum(1 for r in rows if is_sendable_row(r, do_not_email))
    if remaining_sendable == 0:
        _log("No remaining sendable rows. All emails appear to be completed; exiting.")
        return

    history = load_history()
    sent_count = 0
    prior_send = False
    
    # Pre-populate seen_targets with both CSV "Sent" status AND global history.
    seen_targets: set[str] = set(history)
    for existing in rows:
        e = (existing.get("email") or "").strip().lower()
        c = (existing.get("company_name") or "").strip().lower()
        s = (existing.get("status") or "").strip()
        if s == "Sent":
            if e and e != "n/a":
                seen_targets.add(f"email:{e}")
                history.add(f"email:{e}")
            if c:
                seen_targets.add(f"company:{c}")
                history.add(f"company:{c}")
    
    # Sync history back in case CSV had some new "Sent" statuses
    save_history(history)

    def persist_rows() -> None:
        with CSV_PATH.open("w", newline="", encoding="utf-8") as wf:
            writer = csv.DictWriter(wf, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    for row in rows:
        status = (row.get("status") or "").strip()
        if status in TERMINAL_STATUSES or status != "":
            continue

        category = (row.get("category") or "").strip()
        company = (row.get("company_name") or "").strip()
        to_addr = (row.get("email") or "").strip()

        if not company:
            continue
        if not to_addr or to_addr.lower() == "n/a" or "@" not in to_addr:
            row["status"] = "N/A"
            persist_rows()
            _log(f"SKIP category={category} company={company!r}: no email")
            continue

        if to_addr.strip().lower() in do_not_email:
            row["status"] = "Sent"
            persist_rows()
            _log(f"SKIP category={category} company={company!r}: blocked by DO_NOT_EMAIL")
            continue

        tmpl = TEMPLATE_BY_SHEET.get(category)
        if tmpl is None:
            _log(f"SKIP category={category} company={company!r}: no template")
            continue

        # Hard safety: don't ever re-send Tonbo Imaging even if status is wrong.
        if company.strip().lower() == "tonbo imaging":
            row["status"] = "Sent"
            persist_rows()
            _log("SKIP company='Tonbo Imaging': already sent previously; marking Sent")
            continue

        if (
            f"email:{to_addr.strip().lower()}" in seen_targets
            or f"company:{company.strip().lower()}" in seen_targets
        ):
            row["status"] = "Sent"
            persist_rows()
            _log(
                f"SKIP category={category} company={company!r}: duplicate target already sent"
            )
            continue

        if sent_count >= max_per_run:
            _log(f"Reached MAX_EMAILS_PER_RUN={max_per_run}; stopping for today.")
            break

        subject, body = tmpl(company)
        msg = build_message(gmail_user, to_addr, subject, body, RESUME_PATH)

        if prior_send:
            sleep_with_heartbeat(random.randint(delay_min_s, delay_max_s))

        try:
            send_via_gmail_ssl(
                sender=gmail_user,
                app_password=gmail_pw,
                msg=msg,
                ssl_context=ctx,
                timeout_s=smtp_timeout_s,
            )
            row["status"] = "Sent"
            sent_count += 1
            history.add(f"email:{to_addr.strip().lower()}")
            history.add(f"company:{company.strip().lower()}")
            seen_targets.add(f"email:{to_addr.strip().lower()}")
            seen_targets.add(f"company:{company.strip().lower()}")
            save_history(history)
            _log(
                f"SENT category={category} company={company!r} to={to_addr!r} ({sent_count}/{max_per_run})"
            )
        except Exception as e:
            row["status"] = "Invalid" if is_permanent_email_failure(e) else "Failed"
            _log(f"FAILED category={category} company={company!r} to={to_addr!r} error={e!r}")

        prior_send = True
        # Persist after every attempt (crash-safe).
        persist_rows()

    _log("Done.")


if __name__ == "__main__":
    main()


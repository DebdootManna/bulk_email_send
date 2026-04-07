#!/usr/bin/env python3
"""Send personalized bulk emails from company/list.xlsx; update Status after each row."""

from __future__ import annotations

import os
import random
import re
import smtplib
import ssl
import time
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path

from openpyxl import load_workbook

from templates import TEMPLATE_BY_SHEET

EMAIL_REGEX = re.compile(
    r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}",
)

ROOT = Path(__file__).resolve().parent
WORKBOOK_PATH = ROOT / "company" / "list.xlsx"
RESUME_PATH = ROOT / "debdootmanna_resume.pdf"

DEFAULT_DELAY_MIN_S = 180
DEFAULT_DELAY_MAX_S = 420
DEFAULT_SMTP_TIMEOUT_S = 60


def _log(msg: str) -> None:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"[{ts}] {msg}", flush=True)


def normalize_header(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip().lower()


def extract_first_email(text: str | None) -> str | None:
    if not text:
        return None
    m = EMAIL_REGEX.search(str(text))
    return m.group(0) if m else None


def detect_header_row(ws) -> int:
    best_r, best_score = 1, -1
    max_scan = min(6, ws.max_row or 1)
    for r in range(1, max_scan + 1):
        texts: list[str] = []
        for c in range(1, (ws.max_column or 0) + 1):
            texts.append(normalize_header(ws.cell(r, c).value))
        blob = " ".join(t for t in texts if t)
        non_empty = sum(1 for t in texts if t)
        if non_empty < 2:
            continue
        score = 0
        if any("email" in t for t in texts):
            score += 4
        if any("website" in t for t in texts):
            score += 2
        if any("contact" in t for t in texts):
            score += 2
        if any("startup" in t for t in texts):
            score += 3
        if any("company" in t for t in texts):
            score += 2
        if "#" in blob and "focus" in blob:
            score += 2
        if score > best_score:
            best_score = score
            best_r = r
    return best_r if best_score >= 0 else 1


def find_company_column(ws, header_row: int) -> int:
    scored: list[tuple[int, int]] = []
    for c in range(1, (ws.max_column or 0) + 1):
        h = normalize_header(ws.cell(header_row, c).value)
        if not h or h == "#":
            continue
        if "website" in h and "email" not in h:
            continue
        if h in {"focus", "focus area"}:
            continue
        pri = 0
        if "startup" in h:
            pri += 4
        if "company" in h:
            pri += 3
        if "name" in h:
            pri += 1
        if "email" in h and "company" not in h:
            continue
        if pri > 0:
            scored.append((pri, c))
    if scored:
        return max(scored)[1]
    return 1


def find_dedicated_email_column(ws, header_row: int) -> int | None:
    for c in range(1, (ws.max_column or 0) + 1):
        h = normalize_header(ws.cell(header_row, c).value)
        if "email" in h:
            return c
    return None


def find_combined_contact_column(ws, header_row: int) -> int | None:
    for c in range(1, (ws.max_column or 0) + 1):
        h = normalize_header(ws.cell(header_row, c).value)
        if "website or email" in h:
            return c
        if "email / contact" in h:
            return c
    return None


def ensure_status_column(ws, header_row: int) -> int:
    for c in range(1, (ws.max_column or 0) + 1):
        if normalize_header(ws.cell(header_row, c).value) == "status":
            return c
    new_col = (ws.max_column or 0) + 1
    ws.cell(header_row, new_col, value="Status")
    return new_col


def row_contact_email(ws, row: int, email_col: int | None, combined_col: int | None) -> str | None:
    cells: list[str] = []
    if email_col is not None:
        v = ws.cell(row, email_col).value
        if v is not None:
            cells.append(str(v))
    if combined_col is not None:
        v = ws.cell(row, combined_col).value
        if v is not None:
            cells.append(str(v))
    joined = " ".join(cells)
    found = extract_first_email(joined)
    if found:
        return found
    for c in range(1, (ws.max_column or 0) + 1):
        v = ws.cell(row, c).value
        if isinstance(v, str):
            found = extract_first_email(v)
            if found:
                return found
    return None


def company_cell_value(ws, row: int, company_col: int) -> str:
    v = ws.cell(row, company_col).value
    if v is None:
        return ""
    return str(v).strip()


def is_probably_header_like_row(ws, row: int) -> bool:
    """Detect repeated header blocks inside a sheet (common in pasted tables)."""
    cells: list[str] = []
    for c in range(1, min(8, (ws.max_column or 0)) + 1):
        v = ws.cell(row, c).value
        if v is None:
            continue
        s = str(v).strip().lower()
        if s:
            cells.append(s)
    if not cells:
        return False
    blob = " ".join(cells)
    header_tokens = (
        "company",
        "startup",
        "website",
        "public email",
        "contact email",
        "email",
        "focus",
        "focus area",
        "email/contact",
    )
    hits = sum(1 for t in header_tokens if t in blob)
    # Strong signs of a header row embedded mid-sheet.
    if hits >= 2:
        return True
    if blob in {"company name", "startup name", "startup", "company"}:
        return True
    if blob.startswith("format:") or "not listed" in blob:
        return True
    return False


def send_one_email_via_gmail(
    *,
    sender: str,
    app_password: str,
    to_addr: str,
    subject: str,
    body: str,
    resume_path: Path,
    ssl_context: ssl.SSLContext,
    timeout_s: int,
) -> None:
    """Open a fresh SMTP connection per message to avoid stale connections after long sleeps."""
    with smtplib.SMTP_SSL(
        "smtp.gmail.com", 465, context=ssl_context, timeout=timeout_s
    ) as smtp:
        smtp.login(sender, app_password)
        send_one_email(smtp, sender, to_addr, subject, body, resume_path)


def send_one_email(
    smtp: smtplib.SMTP_SSL,
    sender: str,
    to_addr: str,
    subject: str,
    body: str,
    resume_path: Path,
) -> None:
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
    smtp.send_message(msg)

 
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


def main() -> None:
    gmail_user = os.environ.get("GMAIL_ADDRESS")
    gmail_pw = os.environ.get("GMAIL_APP_PASSWORD")
    if not gmail_user or not gmail_pw:
        raise SystemExit(
            "Set GMAIL_ADDRESS and GMAIL_APP_PASSWORD in the environment before running."
        )

    if not WORKBOOK_PATH.is_file():
        raise SystemExit(f"Workbook not found: {WORKBOOK_PATH}")
    if not RESUME_PATH.is_file():
        raise SystemExit(f"Resume PDF not found: {RESUME_PATH}")

    wb = load_workbook(WORKBOOK_PATH)
    ctx = ssl.create_default_context()

    delay_min_s = _get_int_env("EMAIL_DELAY_MIN", DEFAULT_DELAY_MIN_S)
    delay_max_s = _get_int_env("EMAIL_DELAY_MAX", DEFAULT_DELAY_MAX_S)
    if delay_min_s < 0:
        delay_min_s = 0
    if delay_max_s < delay_min_s:
        delay_max_s = delay_min_s

    smtp_timeout_s = _get_int_env("SMTP_TIMEOUT", DEFAULT_SMTP_TIMEOUT_S)
    if smtp_timeout_s <= 0:
        smtp_timeout_s = DEFAULT_SMTP_TIMEOUT_S

    prior_send_attempt = False

    for sheet_name in wb.sheetnames:
        tmpl = TEMPLATE_BY_SHEET.get(sheet_name)
        if tmpl is None:
            _log(f"SKIP sheet {sheet_name!r}: no template registered")
            continue

        ws = wb[sheet_name]
        header_row = detect_header_row(ws)
        company_col = find_company_column(ws, header_row)
        email_col = find_dedicated_email_column(ws, header_row)
        combined_col = find_combined_contact_column(ws, header_row)
        status_col = ensure_status_column(ws, header_row)

        max_row = ws.max_row or 0
        for row in range(header_row + 1, max_row + 1):
            if is_probably_header_like_row(ws, row):
                _log(f"SKIP sheet={sheet_name} row={row}: looks like a repeated header block")
                continue

            status_cell = ws.cell(row, status_col).value
            status_str = str(status_cell).strip() if status_cell is not None else ""
            if status_str == "Sent":
                continue

            company = company_cell_value(ws, row, company_col)
            if not company:
                continue

            to_addr = row_contact_email(ws, row, email_col, combined_col)
            if not to_addr:
                _log(
                    f"SKIP sheet={sheet_name} row={row} company={company!r}: no email found"
                )
                continue

            subject, body = tmpl(company)

            if prior_send_attempt:
                delay = random.randint(delay_min_s, delay_max_s)
                sleep_with_heartbeat(delay)

            try:
                send_one_email_via_gmail(
                    sender=gmail_user,
                    app_password=gmail_pw,
                    to_addr=to_addr,
                    subject=subject,
                    body=body,
                    resume_path=RESUME_PATH,
                    ssl_context=ctx,
                    timeout_s=smtp_timeout_s,
                )
                ws.cell(row, status_col, value="Sent")
                wb.save(WORKBOOK_PATH)
                _log(f"SENT sheet={sheet_name} company={company!r} to={to_addr!r}")
            except Exception as e:
                ws.cell(row, status_col, value="Failed")
                wb.save(WORKBOOK_PATH)
                _log(
                    f"FAILED sheet={sheet_name} company={company!r} to={to_addr!r} error={e!r}"
                )

            prior_send_attempt = True

    _log("Done processing all sheets.")


if __name__ == "__main__":
    main()

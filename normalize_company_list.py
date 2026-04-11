#!/usr/bin/env python3
"""
Normalize company/list.xlsx into lossless CSV exports.

Outputs:
- company/sheets/<SHEET>.csv : per-sheet export (original columns + Status appended if missing)
- company/companies.csv      : combined normalized export with consistent columns + raw snapshot

Nothing is deleted; this is an additive export so you don't lose any information present in Excel.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

from openpyxl import load_workbook

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(r"(?:(?:\+?\d{1,3}[\s\-]?)?(?:\(?\d{2,4}\)?[\s\-]?)?\d{6,12})")
URL_RE = re.compile(r"(https?://[^\s,]+|www\.[^\s,]+|[a-zA-Z0-9\-]+\.[a-zA-Z]{2,}(?:/[^\s,]*)?)")

ROOT = Path(__file__).resolve().parent
XLSX_PATH = ROOT / "company" / "list.xlsx"
OUT_DIR = ROOT / "company"
SHEETS_DIR = OUT_DIR / "sheets"


def _norm(s: object) -> str:
    return "" if s is None else str(s).strip()


def _lower(s: object) -> str:
    return _norm(s).lower()


def _extract_first(pattern: re.Pattern[str], text: str) -> str:
    m = pattern.search(text)
    return m.group(0) if m else ""


def detect_header_row(ws) -> int:
    best_r, best_score = 1, -1
    max_scan = min(10, ws.max_row or 1)
    for r in range(1, max_scan + 1):
        cells = [_lower(ws.cell(r, c).value) for c in range(1, (ws.max_column or 0) + 1)]
        non_empty = sum(1 for x in cells if x)
        if non_empty < 2:
            continue
        blob = " ".join(cells)
        score = 0
        if "email" in blob:
            score += 4
        if "website" in blob:
            score += 2
        if "contact" in blob:
            score += 2
        if "startup" in blob:
            score += 3
        if "company" in blob:
            score += 2
        if "#" in cells:
            score += 1
        if score > best_score:
            best_score = score
            best_r = r
    return best_r if best_score >= 0 else 1


def ensure_status_column(ws, header_row: int) -> int:
    for c in range(1, (ws.max_column or 0) + 1):
        if _lower(ws.cell(header_row, c).value) == "status":
            return c
    new_col = (ws.max_column or 0) + 1
    ws.cell(header_row, new_col, value="Status")
    return new_col


def row_to_list(ws, row: int, max_col: int) -> list[str]:
    return [_norm(ws.cell(row, c).value) for c in range(1, max_col + 1)]


def is_probably_header_like_row(values: list[str]) -> bool:
    blob = " ".join(v.lower() for v in values if v).strip()
    if not blob:
        return False
    header_tokens = (
        "company",
        "company name",
        "startup",
        "startup name",
        "website",
        "public email",
        "contact email",
        "email",
        "focus",
        "focus area",
        "email/contact",
        "email / contact",
        "format:",
    )
    hits = sum(1 for t in header_tokens if t in blob)
    return hits >= 2


def guess_company(values: list[str]) -> str:
    # Prefer first non-empty that isn't numeric-only and isn't a header token.
    for v in values:
        s = v.strip()
        if not s:
            continue
        if s.isdigit():
            continue
        low = s.lower()
        if low in {"#", "company", "company name", "startup", "startup name"}:
            continue
        return s
    return ""


def guess_email(values: list[str]) -> str:
    joined = " ".join(values)
    return _extract_first(EMAIL_RE, joined)


def guess_url(values: list[str]) -> str:
    joined = " ".join(values)
    url = _extract_first(URL_RE, joined)
    if not url:
        return ""
    if "@" in url:
        return ""
    return url


def guess_phone(values: list[str]) -> str:
    joined = " ".join(values)
    p = _extract_first(PHONE_RE, joined)
    # Avoid capturing random short numbers / indices.
    digits = re.sub(r"\D", "", p)
    if len(digits) < 10:
        return ""
    return p


def main() -> None:
    if not XLSX_PATH.is_file():
        raise SystemExit(f"Missing workbook: {XLSX_PATH}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SHEETS_DIR.mkdir(parents=True, exist_ok=True)

    wb = load_workbook(XLSX_PATH)

    combined_path = OUT_DIR / "companies.csv"
    combined_cols = [
        "category",
        "company_name",
        "email",
        "website",
        "phone",
        "status",
        "source_sheet",
        "source_row",
        "raw_values_json",
    ]

    # Preserve status from previous normalized CSV so re-normalization does not reset progress.
    # We use multiple keys to be robust: (company_name, email) and (source_sheet, source_row)
    status_by_email_company: dict[tuple[str, str], str] = {}
    status_by_source: dict[tuple[str, str], str] = {}

    if combined_path.exists():
        with combined_path.open("r", newline="", encoding="utf-8") as pf:
            prev_reader = csv.DictReader(pf)
            for prow in prev_reader:
                s = _norm(prow.get("status", ""))
                if s not in {"Sent", "Failed", "Invalid", "N/A"}:
                    continue
                
                # Robust key 1: (company_name, email)
                c_name = _norm(prow.get("company_name", "")).lower()
                c_email = _norm(prow.get("email", "")).lower()
                if c_name and c_email:
                    status_by_email_company[(c_name, c_email)] = s
                
                # Robust key 2: (source_sheet, source_row)
                s_sheet = _norm(prow.get("source_sheet", ""))
                s_row = _norm(prow.get("source_row", ""))
                if s_sheet and s_row:
                    status_by_source[(s_sheet, s_row)] = s

    combined_rows: list[dict[str, str]] = []

    for sheet in wb.sheetnames:
        ws = wb[sheet]
        header_row = detect_header_row(ws)
        status_col = ensure_status_column(ws, header_row)
        max_col = max(ws.max_column or 0, status_col)

        headers = row_to_list(ws, header_row, max_col)
        if not headers[status_col - 1]:
            headers[status_col - 1] = "Status"

        sheet_csv = SHEETS_DIR / f"{sheet}.csv"
        with sheet_csv.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(headers)

            for r in range(header_row + 1, (ws.max_row or 0) + 1):
                values = row_to_list(ws, r, max_col)
                # Keep repeated headers in per-sheet CSV (lossless), but skip them in normalized combined list.
                writer.writerow(values)

                if is_probably_header_like_row(values):
                    continue

                status = values[status_col - 1].strip()
                company = guess_company(values)
                email = guess_email(values)
                website = guess_url(values)
                phone = guess_phone(values)

                if not company:
                    continue

                if not email:
                    email = "N/A"
                if not website:
                    website = "N/A"
                if not phone:
                    phone = "N/A"
                if not status:
                    status = "N/A" if email == "N/A" else ""

                # Try to restore status from previous run
                # 1. Try (source_sheet, source_row) - exact match if no rows were added/deleted
                prev_status = status_by_source.get((sheet, str(r)))
                
                # 2. Try (company_name, email) - match even if rows shifted
                if not prev_status or prev_status not in {"Sent", "Failed", "Invalid", "N/A"}:
                    prev_status = status_by_email_company.get((company.strip().lower(), email.strip().lower()))

                # Keep durable terminal statuses from previous runs.
                if prev_status in {"Sent", "Failed", "Invalid", "N/A"}:
                    status = prev_status

                combined_rows.append(
                    {
                        "category": sheet,
                        "company_name": company,
                        "email": email,
                        "website": website,
                        "phone": phone,
                        "status": status,
                        "source_sheet": sheet,
                        "source_row": str(r),
                        "raw_values_json": json.dumps(values, ensure_ascii=False),
                    }
                )

    # Hard safety: if Tonbo Imaging was already emailed (per your report), mark all its entries as Sent.
    for row in combined_rows:
        if row.get("company_name", "").strip().lower() == "tonbo imaging":
            row["status"] = "Sent"

    with combined_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=combined_cols)
        writer.writeheader()
        for row in combined_rows:
            writer.writerow(row)

    # Persist Status column header additions back to the workbook (minimal change).
    wb.save(XLSX_PATH)

    print(f"Wrote: {combined_path}")
    print(f"Wrote per-sheet CSVs in: {SHEETS_DIR}")


if __name__ == "__main__":
    main()


# Bulk internship email sender

Python tooling to send personalized internship or job-application emails to companies listed in an Excel workbook, attach your resume, and (optionally) run on a schedule in GitHub Actions so your machine does not need to stay on.

## Project layout

- `send_emails.py` — reads `company/list.xlsx`, sends via Gmail SMTP (SSL, port 465), updates `Status` after each row.
- `normalize_company_list.py` — exports `company/list.xlsx` into **lossless CSVs** and creates `company/companies.csv` with consistent columns.
- `send_emails_csv.py` — sends from `company/companies.csv` and updates `status` so GitHub Actions can batch daily sends.
- `templates.py` — one template function per industry sheet (DEFENCE, BIOTECH, SPACE, …).
- `company/list.xlsx` — company rows; a **Status** column is added automatically if missing (blank = not sent yet, `Sent` = delivered, `Failed` = SMTP/send error).
- `debdootmanna_resume.pdf` — PDF attached to every message.
- `.github/workflows/send_emails.yml` — weekday cron (05:30 UTC / 11:00 IST) plus manual **Run workflow**.

## Local setup

1. Use Python 3.11+ (or any version that supports the type hints used in the scripts).
2. Create a virtual environment and install dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Export Gmail credentials (never commit these):

   ```bash
   export GMAIL_ADDRESS="you@gmail.com"
   export GMAIL_APP_PASSWORD="your-16-char-app-password"
   ```

4. Run:

   ```bash
   python normalize_company_list.py
   python send_emails_csv.py
   ```

The script waits a random **3–7 minutes** between successive sends (after the first) to reduce rate-limit risk. It saves `company/list.xlsx` immediately after each attempted send so progress is not lost.

### Avoiding long “stuck” runs on GitHub Actions

Gmail can drop idle SMTP connections (especially after the 3–7 minute delay). The script therefore opens a **fresh SMTP connection per email** and uses a send timeout.

You can also override delays/timeouts via env vars (useful for testing):

- `EMAIL_DELAY_MIN` / `EMAIL_DELAY_MAX` (seconds; default 180–420)
- `SMTP_TIMEOUT` (seconds; default 60)
- `MAX_EMAILS_PER_RUN` (default 40). This makes GitHub Actions send the next batch tomorrow.

### CSV exports (no data loss)

`normalize_company_list.py` writes:

- `company/sheets/<SHEET>.csv`: per-sheet CSV export of all rows/columns (lossless)
- `company/companies.csv`: combined normalized list with common columns (`company_name`, `email`, `website`, `phone`, `status`) plus `raw_values_json` so every original cell value is preserved even when a sheet has unusual formatting.

### Rows without an email

Some rows may only list a website or contact page. Those are skipped and logged; their **Status** stays blank so you can fix the sheet later. The EDUCATION sheet in the bundled workbook has no email column—add a contact/email column if you want those rows automated.

## Gmail app password

1. Enable [2-Step Verification](https://support.google.com/accounts/answer/185839) on the Google account.
2. Open [Google Account → Security → App passwords](https://myaccount.google.com/apppasswords) (or search “App passwords” while signed in).
3. Create an app password for **Mail** (device can be “Other” / “CLI”).
4. Copy the 16-character password and store it as `GMAIL_APP_PASSWORD` (no spaces).

Use the same account address as `GMAIL_ADDRESS`. Do not use your normal Gmail password in scripts.

## GitHub Actions (scheduled + manual)

### 1. Push to a (private) GitHub repository

```bash
git init
git add .
git commit -m "Initial commit: bulk email automation"
git branch -M main
git remote add origin https://github.com/<you>/<repo>.git
git push -u origin main
```

### 2. Add repository secrets

In the repo: **Settings → Secrets and variables → Actions → New repository secret**.

| Name                 | Value                    |
|----------------------|--------------------------|
| `GMAIL_ADDRESS`      | Your Gmail address       |
| `GMAIL_APP_PASSWORD` | 16-character app password |

The workflow maps these to environment variables for `send_emails.py`.

### 3. Enable Actions

**Settings → Actions → General**: allow Actions (default for new repos is usually fine). The workflow file `send_emails.yml` is picked up automatically.

### 4. Schedule and manual runs

- **Cron:** weekdays at **05:30 UTC** (11:00 IST).
- **Manual:** **Actions → Send bulk emails → Run workflow**.

After each run, the job commits **`company/list.xlsx`** when **Status** cells changed so Gmail progress is reflected in the repo. The commit message includes `[skip ci]` to avoid unnecessary follow-up workflow noise.

### Timeouts and volume

GitHub-hosted jobs have a maximum runtime (commonly six hours). Very large mail batches plus 3–7 minute gaps can approach that limit; split sheets or runs if needed.

## Security notes

- Never commit real credentials; use environment variables locally and **Secrets** on GitHub.
- Keep the repo **private** so the workbook and logs are not public.

## License

Use and modify for your own applications at your own risk; comply with Gmail’s terms and applicable anti-spam laws.

# Bulk Internship Email Sender

A robust Python-based automation system designed to send personalized internship applications to companies listed in an Excel workbook. It features multi-layered status tracking, industry-specific templates, and automated execution via GitHub Actions.

## 🚀 Key Features

- **Personalized Templates:** Industry-specific email bodies (Defense, Biotech, AI, etc.) defined in `templates.py`.
- **Intelligent Status Tracking:** Dual-layer persistence ensures no company receives a duplicate email, even if data files are reset.
- **Automated Workflow:** Scheduled runs via GitHub Actions (weekdays at 11:00 AM IST) with automatic status commits.
- **Robust Normalization:** Lossless conversion from Excel (`.xlsx`) to structured CSVs with header detection and data extraction.
- **Safety Mechanisms:** 
  - **Global History:** A `sent_history.json` file tracks every successful send by company name and email.
  - **Tonbo Safety:** Hardcoded exclusion for specific high-priority companies to prevent accidental re-runs.
  - **Rate Limiting:** Random delays between sends to respect Gmail's SMTP limits.

## 📁 Project Structure

- `send_emails_csv.py`: The core engine. Loads `companies.csv` and `sent_history.json`, sends emails via Gmail SMTP, and updates statuses in real-time.
- `normalize_company_list.py`: Synchronizes the Excel workbook with CSV exports. Preserves "Sent" statuses across runs using robust multi-key matching.
- `templates.py`: Contains logic and content for industry-specific email templates.
- `company/`:
  - `list.xlsx`: The source of truth (Excel).
  - `companies.csv`: The normalized, flat version used for execution.
  - `sent_history.json`: The global "DNA" of sent emails (Company + Email pairs).
  - `sheets/`: Individual CSV exports for every tab in the Excel file.
- `debdootmanna_resume.pdf`: The resume attached to every outgoing email.
- `.github/workflows/send_emails.yml`: The CI/CD pipeline for automated daily sends.

## 🛠️ System Workflow

1.  **Normalization:** `normalize_company_list.py` reads `list.xlsx`. It detects headers, extracts emails/websites, and matches them against the existing `companies.csv` and `sent_history.json` to preserve previous "Sent" statuses.
2.  **Validation:** `send_emails_csv.py` performs a final check. It skips any row where the status is already "Sent" or the company/email exists in the global `sent_history.json`.
3.  **Transmission:** For each valid row, it:
    - Generates a personalized body.
    - Connects to Gmail SMTP (SSL).
    - Attaches the resume.
    - Updates the status to "Sent" locally.
    - Appends the target to `sent_history.json`.
4.  **Persistence:** The GitHub Action commits the updated `list.xlsx`, `companies.csv`, and `sent_history.json` back to the repository, ensuring the next run starts with perfect knowledge of the past.

## 💻 Local Setup

1.  **Environment:** Python 3.11+
2.  **Install Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```
3.  **Configure Credentials:**
    ```bash
    export GMAIL_ADDRESS="your-email@gmail.com"
    export GMAIL_APP_PASSWORD="your-16-character-app-password"
    ```
4.  **Run Pipeline:**
    ```bash
    python normalize_company_list.py
    python send_emails_csv.py
    ```

## ⚙️ Configuration (Environment Variables)

- `EMAIL_DELAY_MIN` / `EMAIL_DELAY_MAX`: Random delay range between emails (default: 5-15s for fast testing, 180-420s recommended for production).
- `MAX_EMAILS_PER_RUN`: Limits daily volume (default: 40).
- `SMTP_TIMEOUT`: Connection timeout in seconds (default: 60).
- `DO_NOT_EMAIL`: Comma-separated list of emails to blacklist.

## 🔒 Security Notes

- **Private Repository:** Keep this repository private to protect your resume and the list of companies.
- **Secrets:** Use GitHub Actions Secrets for `GMAIL_ADDRESS` and `GMAIL_APP_PASSWORD`.
- **App Passwords:** Always use a Google App Password, never your primary account password.

## 📄 License

Internal tool for internship applications. Use responsibly and in compliance with anti-spam regulations.

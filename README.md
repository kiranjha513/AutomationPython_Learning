# AutomationPython_Learning

## Birthday Email Agent

This repository includes a small Python scheduler agent that can send birthday
emails to team members automatically.

### How it works

- Team member birthdays are stored in `team_birthdays.csv`.
- `.github/workflows/birthday-email-agent.yml` runs the agent every day at
  09:00 UTC.
- `birthday_email_agent.py` checks whose birthday matches the current date and
  sends a greeting email using SMTP.
- You can also run the workflow manually with `workflow_dispatch` in dry-run
  mode before enabling real email delivery.

### Update team birthdays

Edit `team_birthdays.csv`:

```csv
name,email,birthday
Example Team Member,teammate@example.com,08-07
```

Accepted birthday formats:

- `MM-DD` (recommended for recurring birthdays)
- `YYYY-MM-DD` (the year is ignored for matching)

### Configure GitHub secrets

Add these repository secrets in GitHub before sending real emails:

| Secret | Description |
| --- | --- |
| `SMTP_HOST` | SMTP server host, for example `smtp.gmail.com`. |
| `SMTP_PORT` | SMTP server port. Defaults to `587` if omitted. |
| `SMTP_USERNAME` | SMTP login username, if required by your provider. |
| `SMTP_PASSWORD` | SMTP login password or app password. |
| `MAIL_FROM` | Sender email address. |
| `BIRTHDAY_BCC` | Optional comma-separated BCC recipients. |

Optional repository variables:

| Variable | Default | Description |
| --- | --- | --- |
| `BIRTHDAY_TIMEZONE` | `UTC` | Timezone used to decide today's date. |
| `BIRTHDAY_LEAP_DAY_POLICY` | `feb28` | Use `feb28`, `mar1`, or `skip` for Feb 29 birthdays in non-leap years. |
| `BIRTHDAY_CC` | empty | Optional comma-separated CC recipients. |
| `BIRTHDAY_SUBJECT_TEMPLATE` | `Happy Birthday, {name}!` | Email subject template. |
| `BIRTHDAY_BODY_TEMPLATE` | built-in greeting | Email body template. |
| `SMTP_USE_TLS` | `true` | Whether to use STARTTLS. |
| `SMTP_USE_SSL` | `false` | Whether to connect with SMTP over SSL. |
| `MAIL_FROM_NAME` | `Birthday Agent` | Friendly sender name. |

Available template values are `{name}`, `{email}`, `{birthday}`, and `{date}`.

### Run locally

Dry-run for a specific date:

```bash
python birthday_email_agent.py --date 2026-08-07 --dry-run
```

Run unit tests:

```bash
python -m unittest discover -s tests
```

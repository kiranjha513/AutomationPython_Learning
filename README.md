# AutomationPython_Learning

## Birthday reminder agent

This repository includes a small Python agent that checks a team-member JSON file
for birthdays, creates a friendly reminder message, and sends it to your team by
email. If `OPENAI_API_KEY` is configured, the email body is generated with
ChatGPT. If it is not configured, the agent uses a safe built-in message.

Example: if Miss X has a birthday on `9 Aug`, the agent can send a reminder to
the team on 9 August, or a few days earlier by using `--lead-days`.

### Team member file

Copy the example file and edit it with your real team data:

```bash
cp data/team_members.example.json data/team_members.json
```

Supported birthday formats include:

- `9 Aug`
- `Aug 9`
- `1995-08-09`
- `08-09`

Example:

```json
[
  {
    "name": "Miss X",
    "birthday": "9 Aug",
    "email": "miss.x@example.com"
  }
]
```

### Email configuration

Set these environment variables before sending real emails:

```bash
export SMTP_HOST="smtp.gmail.com"
export SMTP_PORT="587"
export SMTP_USERNAME="your-smtp-user@example.com"
export SMTP_PASSWORD="your-smtp-password-or-app-password"
export SMTP_FROM="birthday-reminder@example.com"
export TEAM_EMAILS="team@example.com,manager@example.com"
```

For ChatGPT-generated message text, also set:

```bash
export OPENAI_API_KEY="your-openai-api-key"
export OPENAI_MODEL="gpt-4o-mini"
```

`OPENAI_MODEL` is optional. The agent falls back to a standard reminder message
if ChatGPT is not configured or the API call fails.

### Run once

Preview the reminder without sending email:

```bash
python3 -m birthday_reminder_agent.agent \
  --members data/team_members.example.json \
  --today 2026-08-09 \
  --dry-run
```

Send real email reminders for today's birthdays:

```bash
python3 -m birthday_reminder_agent.agent --members data/team_members.json
```

Send reminders one day before the birthday:

```bash
python3 -m birthday_reminder_agent.agent \
  --members data/team_members.json \
  --lead-days 1
```

### Schedule it

Use cron on a server or VM to run the agent every morning:

```cron
0 9 * * * cd /path/to/AutomationPython_Learning && /usr/bin/python3 -m birthday_reminder_agent.agent --members data/team_members.json
```

Alternatively, keep the process running and let it check every 24 hours:

```bash
python3 -m birthday_reminder_agent.agent \
  --members data/team_members.json \
  --watch \
  --interval-seconds 86400
```

Cron is usually preferred because it is simpler to restart and monitor.

### Run tests

```bash
python3 -m unittest discover -s tests
```

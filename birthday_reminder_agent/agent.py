"""Birthday reminder scheduler and email agent.

The agent reads team member birthdays from JSON, checks who has a birthday on
the target date, creates a friendly reminder message, and sends it by SMTP.
When OPENAI_API_KEY is configured, the message is generated with ChatGPT;
otherwise a deterministic fallback message is used so reminders still work.
"""

from __future__ import annotations

import argparse
import json
import os
import smtplib
import ssl
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from email.message import EmailMessage
from pathlib import Path
from typing import Iterable, Sequence


DEFAULT_DATA_FILE = Path("data/team_members.example.json")
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"


@dataclass(frozen=True)
class TeamMember:
    """A team member with a birthday and optional email address."""

    name: str
    birthday: date
    email: str | None = None

    @property
    def birthday_label(self) -> str:
        return f"{self.birthday.day} {self.birthday.strftime('%B')}"


@dataclass(frozen=True)
class Reminder:
    """Birthday reminder email payload."""

    member: TeamMember
    subject: str
    body: str


class ConfigurationError(ValueError):
    """Raised when required runtime configuration is missing or invalid."""


def parse_birthday(value: str) -> date:
    """Parse a birthday string and normalize it to an arbitrary reference year."""

    value = value.strip()
    if not value:
        raise ValueError("birthday cannot be empty")

    try:
        parsed_date = date.fromisoformat(value)
        return date(2000, parsed_date.month, parsed_date.day)
    except ValueError:
        pass

    text_formats = ("%d %b", "%d %B", "%b %d", "%B %d")
    for birthday_format in text_formats:
        try:
            parsed = datetime.strptime(f"{value} 2000", f"{birthday_format} %Y")
            return date(2000, parsed.month, parsed.day)
        except ValueError:
            continue

    numeric_formats = ("%m-%d", "%d-%m")
    for birthday_format in numeric_formats:
        try:
            parsed = datetime.strptime(f"{value}-2000", f"{birthday_format}-%Y")
            return date(2000, parsed.month, parsed.day)
        except ValueError:
            continue

    raise ValueError(
        f"unsupported birthday format {value!r}; use examples like '9 Aug', "
        "'Aug 9', '08-09', or '1995-08-09'"
    )


def load_team_members(path: Path) -> list[TeamMember]:
    """Load team members from a JSON file."""

    try:
        raw_members = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ConfigurationError(f"team member file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigurationError(f"invalid JSON in {path}: {exc}") from exc

    if not isinstance(raw_members, list):
        raise ConfigurationError("team member file must contain a JSON array")

    members: list[TeamMember] = []
    for index, item in enumerate(raw_members, start=1):
        if not isinstance(item, dict):
            raise ConfigurationError(f"team member #{index} must be an object")

        name = str(item.get("name", "")).strip()
        birthday = str(item.get("birthday", "")).strip()
        email = str(item.get("email", "")).strip() or None

        if not name:
            raise ConfigurationError(f"team member #{index} is missing name")
        if not birthday:
            raise ConfigurationError(f"team member {name!r} is missing birthday")

        try:
            parsed_birthday = parse_birthday(birthday)
        except ValueError as exc:
            raise ConfigurationError(f"team member {name!r}: {exc}") from exc

        members.append(TeamMember(name=name, birthday=parsed_birthday, email=email))

    return members


def birthdays_for_date(
    members: Iterable[TeamMember], today: date, lead_days: int = 0
) -> list[TeamMember]:
    """Return team members with birthdays on today plus lead_days."""

    target_date = today + timedelta(days=lead_days)
    return [
        member
        for member in members
        if (member.birthday.month, member.birthday.day)
        == (target_date.month, target_date.day)
    ]


def comma_separated(value: str | None) -> list[str]:
    """Split a comma-separated environment variable or CLI value."""

    if not value:
        return []
    return [part.strip() for part in value.split(",") if part.strip()]


def default_recipients(members: Sequence[TeamMember]) -> list[str]:
    """Use member email addresses as a fallback recipient list."""

    return [member.email for member in members if member.email]


class ChatGPTMessageGenerator:
    """Generate birthday reminder copy with ChatGPT when configured."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout_seconds: int = 20,
    ) -> None:
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model or os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL)
        self.timeout_seconds = timeout_seconds

    def generate(self, member: TeamMember) -> str:
        if not self.api_key:
            return fallback_message(member)

        prompt = (
            "Write a concise, warm team email reminding everyone that "
            f"{member.name}'s birthday is on {member.birthday_label}. "
            "Keep it professional, cheerful, and under 90 words. "
            "Do not invent personal details."
        )
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You write friendly workplace birthday reminder emails."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.7,
        }

        request = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(
                request, timeout=self.timeout_seconds
            ) as response:
                response_payload = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            return fallback_message(member)

        try:
            content = response_payload["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            return fallback_message(member)

        return str(content).strip() or fallback_message(member)


class EmailSender:
    """SMTP email sender for reminder messages."""

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        username: str | None = None,
        password: str | None = None,
        sender: str | None = None,
        use_tls: bool = True,
    ) -> None:
        self.host = host or os.getenv("SMTP_HOST")
        self.port = port or int(os.getenv("SMTP_PORT", "587"))
        self.username = username or os.getenv("SMTP_USERNAME")
        self.password = password or os.getenv("SMTP_PASSWORD")
        self.sender = sender or os.getenv("SMTP_FROM") or self.username
        self.use_tls = use_tls

    def send(self, recipients: Sequence[str], reminder: Reminder) -> None:
        if not recipients:
            raise ConfigurationError("no email recipients configured")
        if not self.host:
            raise ConfigurationError("SMTP_HOST is required to send email")
        if not self.sender:
            raise ConfigurationError("SMTP_FROM or SMTP_USERNAME is required")

        message = EmailMessage()
        message["From"] = self.sender
        message["To"] = ", ".join(recipients)
        message["Subject"] = reminder.subject
        message.set_content(reminder.body)

        with smtplib.SMTP(self.host, self.port) as smtp:
            if self.use_tls:
                smtp.starttls(context=ssl.create_default_context())
            if self.username and self.password:
                smtp.login(self.username, self.password)
            smtp.send_message(message)


def fallback_message(member: TeamMember) -> str:
    """Create a safe reminder message when ChatGPT is unavailable."""

    return (
        f"Hello team,\n\n"
        f"This is a friendly reminder that {member.name}'s birthday is on "
        f"{member.birthday_label}.\n\n"
        "Please join in sending warm wishes and making the day special.\n\n"
        "Best,\nBirthday Reminder Agent"
    )


def build_reminder(
    member: TeamMember, generator: ChatGPTMessageGenerator
) -> Reminder:
    """Build the reminder subject and body for one birthday."""

    subject = f"Birthday reminder: {member.name} on {member.birthday_label}"
    return Reminder(member=member, subject=subject, body=generator.generate(member))


def run_once(
    member_file: Path,
    today: date,
    lead_days: int,
    recipients: Sequence[str],
    dry_run: bool,
) -> int:
    """Check birthdays once and send or print reminders."""

    members = load_team_members(member_file)
    birthday_members = birthdays_for_date(members, today=today, lead_days=lead_days)
    if not birthday_members:
        target = today + timedelta(days=lead_days)
        print(f"No birthdays found for {target.isoformat()}.")
        return 0

    generator = ChatGPTMessageGenerator()
    sender = EmailSender()
    email_recipients = list(recipients) or default_recipients(members)

    for member in birthday_members:
        reminder = build_reminder(member, generator)
        if dry_run:
            print("--- DRY RUN EMAIL ---")
            print(f"To: {', '.join(email_recipients) or '(no recipients)'}")
            print(f"Subject: {reminder.subject}")
            print()
            print(reminder.body)
            print()
        else:
            sender.send(email_recipients, reminder)
            print(f"Sent birthday reminder for {member.name}.")

    return 0


def parse_date(value: str) -> date:
    """Parse an ISO date argument."""

    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("expected YYYY-MM-DD") from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Send birthday reminder emails for team members."
    )
    parser.add_argument(
        "--members",
        type=Path,
        default=DEFAULT_DATA_FILE,
        help="Path to JSON team member data.",
    )
    parser.add_argument(
        "--today",
        type=parse_date,
        default=date.today(),
        help="Override today's date for testing, using YYYY-MM-DD.",
    )
    parser.add_argument(
        "--lead-days",
        type=int,
        default=0,
        help="Remind this many days before the birthday.",
    )
    parser.add_argument(
        "--recipients",
        default=os.getenv("TEAM_EMAILS", ""),
        help="Comma-separated team email recipients. Defaults to TEAM_EMAILS.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print reminders instead of sending email.",
    )
    parser.add_argument(
        "--watch",
        action="store_true",
        help="Keep running and check once per interval.",
    )
    parser.add_argument(
        "--interval-seconds",
        type=int,
        default=24 * 60 * 60,
        help="Polling interval when --watch is enabled.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    recipients = comma_separated(args.recipients)

    try:
        if not args.watch:
            return run_once(
                member_file=args.members,
                today=args.today,
                lead_days=args.lead_days,
                recipients=recipients,
                dry_run=args.dry_run,
            )

        while True:
            run_once(
                member_file=args.members,
                today=date.today(),
                lead_days=args.lead_days,
                recipients=recipients,
                dry_run=args.dry_run,
            )
            time.sleep(args.interval_seconds)
    except ConfigurationError as exc:
        parser.error(str(exc))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

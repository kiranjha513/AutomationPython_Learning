"""Send birthday greeting emails for team members.

Team members are loaded from a CSV file with columns:

    name,email,birthday

The birthday value may be either MM-DD or YYYY-MM-DD. The year is ignored
when deciding whether the birthday is today.
"""

from __future__ import annotations

import argparse
import csv
import os
import smtplib
import ssl
from dataclasses import dataclass
from datetime import date, datetime
from email.message import EmailMessage
from pathlib import Path
from typing import Iterable
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


DEFAULT_CSV_PATH = "team_birthdays.csv"
DEFAULT_SUBJECT_TEMPLATE = "Happy Birthday, {name}!"
DEFAULT_BODY_TEMPLATE = """Hi {name},

Wishing you a very happy birthday! Have a wonderful day.

Best,
Team
"""


@dataclass(frozen=True)
class TeamMember:
    name: str
    email: str
    birthday: str


@dataclass(frozen=True)
class SmtpConfig:
    host: str
    port: int
    username: str | None
    password: str | None
    mail_from: str
    mail_from_name: str | None
    use_tls: bool
    use_ssl: bool
    cc: tuple[str, ...]
    bcc: tuple[str, ...]


def parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None or value == "":
        return default

    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def parse_recipients(value: str | None) -> tuple[str, ...]:
    if not value:
        return ()

    normalized = value.replace(";", ",")
    return tuple(address.strip() for address in normalized.split(",") if address.strip())


def load_team_members(csv_path: str | Path) -> list[TeamMember]:
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Team birthday CSV not found: {path}")

    with path.open(newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        required_fields = {"name", "email", "birthday"}
        missing_fields = required_fields - set(reader.fieldnames or [])
        if missing_fields:
            missing = ", ".join(sorted(missing_fields))
            raise ValueError(f"Team birthday CSV is missing required column(s): {missing}")

        members: list[TeamMember] = []
        for row_number, row in enumerate(reader, start=2):
            name = (row.get("name") or "").strip()
            email = (row.get("email") or "").strip()
            birthday = (row.get("birthday") or "").strip()

            if not any((name, email, birthday)):
                continue
            if not all((name, email, birthday)):
                raise ValueError(
                    f"Row {row_number} must include name, email, and birthday values"
                )

            members.append(TeamMember(name=name, email=email, birthday=birthday))

    return members


def parse_birthday(value: str) -> tuple[int, int]:
    stripped_value = value.strip()

    if len(stripped_value) == 5 and stripped_value.count("-") == 1:
        month_text, day_text = stripped_value.split("-")
        try:
            month = int(month_text)
            day = int(day_text)
        except ValueError:
            month = day = 0
        if is_valid_month_day(month, day):
            return month, day
    else:
        try:
            parsed = date.fromisoformat(stripped_value)
            return parsed.month, parsed.day
        except ValueError:
            pass

    raise ValueError(
        f"Unsupported birthday '{value}'. Use MM-DD or YYYY-MM-DD format."
    )


def is_valid_month_day(month: int, day: int) -> bool:
    days_by_month = {
        1: 31,
        2: 29,
        3: 31,
        4: 30,
        5: 31,
        6: 30,
        7: 31,
        8: 31,
        9: 30,
        10: 31,
        11: 30,
        12: 31,
    }
    return 1 <= day <= days_by_month.get(month, 0)


def birthday_matches(
    birthday: str, today: date, leap_day_policy: str = "feb28"
) -> bool:
    birth_month, birth_day = parse_birthday(birthday)

    if birth_month == today.month and birth_day == today.day:
        return True

    if birth_month == 2 and birth_day == 29 and not is_leap_year(today.year):
        normalized_policy = leap_day_policy.lower()
        if normalized_policy == "feb28":
            return today.month == 2 and today.day == 28
        if normalized_policy == "mar1":
            return today.month == 3 and today.day == 1
        if normalized_policy == "skip":
            return False
        raise ValueError(
            "Invalid leap day policy. Use one of: feb28, mar1, skip."
        )

    return False


def is_leap_year(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def birthday_members(
    members: Iterable[TeamMember], today: date, leap_day_policy: str = "feb28"
) -> list[TeamMember]:
    return [
        member
        for member in members
        if birthday_matches(member.birthday, today, leap_day_policy)
    ]


def get_today(timezone_name: str) -> date:
    try:
        timezone = ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError as error:
        raise ValueError(f"Unknown timezone: {timezone_name}") from error

    return datetime.now(timezone).date()


def smtp_config_from_env() -> SmtpConfig:
    host = os.environ.get("SMTP_HOST", "").strip()
    mail_from = os.environ.get("MAIL_FROM", "").strip()

    if not host:
        raise ValueError("SMTP_HOST environment variable is required")
    if not mail_from:
        raise ValueError("MAIL_FROM environment variable is required")

    return SmtpConfig(
        host=host,
        port=int(os.environ.get("SMTP_PORT", "587")),
        username=os.environ.get("SMTP_USERNAME") or None,
        password=os.environ.get("SMTP_PASSWORD") or None,
        mail_from=mail_from,
        mail_from_name=os.environ.get("MAIL_FROM_NAME") or None,
        use_tls=parse_bool(os.environ.get("SMTP_USE_TLS"), default=True),
        use_ssl=parse_bool(os.environ.get("SMTP_USE_SSL"), default=False),
        cc=parse_recipients(os.environ.get("BIRTHDAY_CC")),
        bcc=parse_recipients(os.environ.get("BIRTHDAY_BCC")),
    )


def format_sender(config: SmtpConfig) -> str:
    if not config.mail_from_name:
        return config.mail_from

    return f"{config.mail_from_name} <{config.mail_from}>"


def build_message(
    member: TeamMember,
    today: date,
    config: SmtpConfig,
    subject_template: str,
    body_template: str,
) -> EmailMessage:
    template_values = {
        "name": member.name,
        "email": member.email,
        "birthday": member.birthday,
        "date": today.isoformat(),
    }

    message = EmailMessage()
    message["From"] = format_sender(config)
    message["To"] = member.email
    if config.cc:
        message["Cc"] = ", ".join(config.cc)
    message["Subject"] = subject_template.format(**template_values)
    message.set_content(body_template.format(**template_values))

    return message


def send_birthday_emails(
    members: Iterable[TeamMember],
    today: date,
    config: SmtpConfig,
    subject_template: str,
    body_template: str,
) -> int:
    sent_count = 0
    context = ssl.create_default_context()

    if config.use_ssl:
        smtp_factory = smtplib.SMTP_SSL
    else:
        smtp_factory = smtplib.SMTP

    with smtp_factory(config.host, config.port) as smtp_server:
        if config.use_tls and not config.use_ssl:
            smtp_server.starttls(context=context)
        if config.username and config.password:
            smtp_server.login(config.username, config.password)

        for member in members:
            message = build_message(
                member=member,
                today=today,
                config=config,
                subject_template=subject_template,
                body_template=body_template,
            )
            recipients = [member.email, *config.cc, *config.bcc]
            smtp_server.send_message(message, to_addrs=recipients)
            sent_count += 1

    return sent_count


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Send birthday emails for team members whose birthday is today."
    )
    parser.add_argument(
        "--csv",
        default=os.environ.get("TEAM_BIRTHDAYS_CSV", DEFAULT_CSV_PATH),
        help=f"Path to the team birthday CSV. Defaults to {DEFAULT_CSV_PATH}.",
    )
    parser.add_argument(
        "--date",
        help="Override today's date for testing, in YYYY-MM-DD format.",
    )
    parser.add_argument(
        "--timezone",
        default=os.environ.get("BIRTHDAY_TIMEZONE", "UTC"),
        help="Timezone used when calculating today's date. Defaults to UTC.",
    )
    parser.add_argument(
        "--leap-day-policy",
        default=os.environ.get("BIRTHDAY_LEAP_DAY_POLICY", "feb28"),
        choices=("feb28", "mar1", "skip"),
        help="When to send Feb 29 birthdays in non-leap years.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=parse_bool(os.environ.get("BIRTHDAY_DRY_RUN"), default=False),
        help="Print matching members without sending email.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    today = (
        date.fromisoformat(args.date)
        if args.date
        else get_today(args.timezone)
    )
    members = load_team_members(args.csv)
    matches = birthday_members(members, today, args.leap_day_policy)

    if not matches:
        print(f"No birthdays found for {today.isoformat()}.")
        return 0

    if args.dry_run:
        names = ", ".join(member.name for member in matches)
        print(f"Dry run: found {len(matches)} birthday(s) for {today}: {names}")
        return 0

    config = smtp_config_from_env()
    subject_template = (
        os.environ.get("BIRTHDAY_SUBJECT_TEMPLATE") or DEFAULT_SUBJECT_TEMPLATE
    )
    body_template = os.environ.get("BIRTHDAY_BODY_TEMPLATE") or DEFAULT_BODY_TEMPLATE
    sent_count = send_birthday_emails(
        members=matches,
        today=today,
        config=config,
        subject_template=subject_template,
        body_template=body_template,
    )

    print(f"Sent {sent_count} birthday email(s) for {today.isoformat()}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

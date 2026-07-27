import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path
from unittest.mock import patch

from birthday_reminder_agent.agent import (
    ChatGPTMessageGenerator,
    TeamMember,
    birthdays_for_date,
    load_team_members,
    parse_birthday,
    run_once,
)


class BirthdayReminderAgentTests(unittest.TestCase):
    def test_parse_birthday_accepts_common_formats(self) -> None:
        expected = date(2000, 8, 9)

        self.assertEqual(parse_birthday("9 Aug"), expected)
        self.assertEqual(parse_birthday("Aug 9"), expected)
        self.assertEqual(parse_birthday("1995-08-09"), expected)
        self.assertEqual(parse_birthday("08-09"), expected)
        self.assertEqual(parse_birthday("29 Feb"), date(2000, 2, 29))

    def test_birthdays_for_date_supports_lead_days(self) -> None:
        members = [
            TeamMember(name="Miss X", birthday=date(2000, 8, 9)),
            TeamMember(name="Mr Y", birthday=date(2000, 8, 10)),
        ]

        matches = birthdays_for_date(
            members, today=date(2026, 8, 8), lead_days=1
        )

        self.assertEqual([member.name for member in matches], ["Miss X"])

    def test_load_team_members_from_json(self) -> None:
        member_file = self.write_members(
            [{"name": "Miss X", "birthday": "9 Aug", "email": "x@example.com"}]
        )

        members = load_team_members(member_file)

        self.assertEqual(len(members), 1)
        self.assertEqual(members[0].name, "Miss X")
        self.assertEqual(members[0].birthday, date(2000, 8, 9))
        self.assertEqual(members[0].email, "x@example.com")

    def test_chatgpt_generator_uses_fallback_without_api_key(self) -> None:
        member = TeamMember(name="Miss X", birthday=date(2000, 8, 9))

        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}, clear=False):
            message = ChatGPTMessageGenerator().generate(member)

        self.assertIn("Miss X", message)
        self.assertIn("9 August", message)

    def test_run_once_dry_run_prints_reminder(self) -> None:
        member_file = self.write_members(
            [{"name": "Miss X", "birthday": "9 Aug", "email": "x@example.com"}]
        )
        output = io.StringIO()

        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}, clear=False):
            with redirect_stdout(output):
                exit_code = run_once(
                    member_file=member_file,
                    today=date(2026, 8, 9),
                    lead_days=0,
                    recipients=["team@example.com"],
                    dry_run=True,
                )

        self.assertEqual(exit_code, 0)
        self.assertIn("DRY RUN EMAIL", output.getvalue())
        self.assertIn("team@example.com", output.getvalue())
        self.assertIn("Miss X", output.getvalue())

    def write_members(self, members: list[dict[str, str]]) -> Path:
        temporary = tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", encoding="utf-8", delete=False
        )
        with temporary:
            json.dump(members, temporary)
        self.addCleanup(lambda: Path(temporary.name).unlink(missing_ok=True))
        return Path(temporary.name)


if __name__ == "__main__":
    unittest.main()

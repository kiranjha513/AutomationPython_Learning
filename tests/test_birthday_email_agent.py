from birthday_email_agent import (
    SmtpConfig,
    birthday_matches,
    birthday_members,
    build_message,
    load_team_members,
    TeamMember,
)
from datetime import date
from pathlib import Path
import tempfile
import unittest


class BirthdayEmailAgentTest(unittest.TestCase):
    def test_birthday_matches_mm_dd_format(self):
        self.assertTrue(birthday_matches("08-07", date(2026, 8, 7)))
        self.assertFalse(birthday_matches("08-08", date(2026, 8, 7)))

    def test_birthday_matches_iso_format_ignores_year(self):
        self.assertTrue(birthday_matches("1990-08-07", date(2026, 8, 7)))

    def test_birthday_matches_leap_day_policy(self):
        self.assertTrue(birthday_matches("02-29", date(2025, 2, 28), "feb28"))
        self.assertTrue(birthday_matches("02-29", date(2025, 3, 1), "mar1"))
        self.assertFalse(birthday_matches("02-29", date(2025, 2, 28), "skip"))

    def test_birthday_members_filters_matching_members(self):
        members = [
            TeamMember(name="Asha", email="asha@example.com", birthday="08-07"),
            TeamMember(name="Noah", email="noah@example.com", birthday="08-08"),
        ]

        matches = birthday_members(members, date(2026, 8, 7))

        self.assertEqual(matches, [members[0]])

    def test_load_team_members_from_csv(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            csv_path = Path(tmp_dir) / "team_birthdays.csv"
            csv_path.write_text(
                "name,email,birthday\n"
                "Asha,asha@example.com,08-07\n"
                "\n"
                "Noah,noah@example.com,1991-08-08\n",
                encoding="utf-8",
            )

            members = load_team_members(csv_path)

        self.assertEqual(
            members,
            [
                TeamMember(name="Asha", email="asha@example.com", birthday="08-07"),
                TeamMember(
                    name="Noah",
                    email="noah@example.com",
                    birthday="1991-08-08",
                ),
            ],
        )

    def test_load_team_members_requires_columns(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            csv_path = Path(tmp_dir) / "team_birthdays.csv"
            csv_path.write_text("name,email\nAsha,asha@example.com\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "birthday"):
                load_team_members(csv_path)

    def test_build_message_adds_cc_and_formats_template_values(self):
        config = SmtpConfig(
            host="smtp.example.com",
            port=587,
            username=None,
            password=None,
            mail_from="team@example.com",
            mail_from_name="Team Bot",
            use_tls=True,
            use_ssl=False,
            cc=("leaders@example.com",),
            bcc=(),
        )
        member = TeamMember(name="Asha", email="asha@example.com", birthday="08-07")

        message = build_message(
            member=member,
            today=date(2026, 8, 7),
            config=config,
            subject_template="Happy Birthday, {name}!",
            body_template="Today is {date}. Enjoy, {name}!",
        )

        self.assertEqual(message["From"], "Team Bot <team@example.com>")
        self.assertEqual(message["To"], "asha@example.com")
        self.assertEqual(message["Cc"], "leaders@example.com")
        self.assertEqual(message["Subject"], "Happy Birthday, Asha!")
        self.assertEqual(message.get_content(), "Today is 2026-08-07. Enjoy, Asha!\n")


if __name__ == "__main__":
    unittest.main()

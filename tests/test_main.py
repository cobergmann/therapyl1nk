"""Saved-data failures and reset confirmation."""

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

import main
from app.services.admin import AdminService
from app.services.auth import AuthService
from app.storage.repository import Repository
from app.storage.seed import create_demo_data


class TestMain(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.repo = Repository(self.folder.name)
        create_demo_data(self.repo)

    def run_main(self, args, answers=()):
        output = io.StringIO()
        with (
            mock.patch.object(main, "DATA_FOLDER", self.folder.name),
            mock.patch("sys.argv", ["main.py", *args]),
            mock.patch("builtins.input", side_effect=answers),
            redirect_stdout(output),
        ):
            main.main()
        return output.getvalue()

    def test_reset_requires_explicit_confirmation(self):
        record = self.repo.get_user_by_username("admin")
        record["first_name"] = "Edited"
        self.repo.update("users", record)
        self.repo.add("assessments", {"patient_id": 5, "kind": "GAD7", "total": 0})
        assessments = self.repo.get_all("assessments")
        audit = self.repo.get_all("audit_log")
        for answer in ("", "n", "q"):
            with self.subTest(answer=answer):
                output = self.run_main(["--reset"], [answer])
                self.assertIn("Nothing was changed", output)
                self.assertEqual(
                    self.repo.get_user_by_username("admin")["first_name"], "Edited"
                )
                self.assertEqual(self.repo.get_all("assessments"), assessments)
                self.assertEqual(self.repo.get_all("audit_log"), audit)

    def test_confirmed_reset_restores_demo_data(self):
        record = self.repo.get_user_by_username("admin")
        record["first_name"] = "Edited"
        self.repo.update("users", record)
        self.repo.add("moods", {"patient_id": 1, "level": 3})
        self.repo.add("assessments", {"patient_id": 5, "kind": "GAD7", "total": 0})
        self.assertTrue(self.repo.get_all("audit_log"))
        output = self.run_main(["--reset"], ["yes"])
        self.assertIn("Demo data restored", output)
        self.assertEqual(self.repo.get_user_by_username("admin")["first_name"], "Sam")
        moods = self.repo.get_all("moods")
        self.assertEqual(len(moods), 7 * 30)
        self.assertTrue(all(mood.get("date") for mood in moods))
        self.assertEqual(self.repo.get_all("assessments"), [])
        self.assertFalse(
            os.path.exists(os.path.join(self.folder.name, "assessments.json"))
        )
        self.assertEqual(self.repo.get_all("audit_log"), [])
        output = self.run_main([], ["admin", "", "6", "0", "q"])
        self.assertIn("No audit entries yet.", output)

    def test_interrupted_reset_keeps_saved_data(self):
        before = self.repo.get_all("users")
        with self.assertRaises(EOFError):
            self.run_main(["--reset"], [EOFError()])
        self.assertEqual(self.repo.get_all("users"), before)

    def test_test_email_reports_smtp_acceptance_without_starting_app(self):
        with (
            mock.patch.object(main, "EmailService") as email_service,
            mock.patch.object(main, "run") as run,
        ):
            email_service.return_value.send.return_value = "sent"
            output = self.run_main(["--test-email", "tester@example.com"])

        email_service.return_value.send.assert_called_once_with(
            "tester@example.com",
            "TherapyLink SMTP test",
            "This is a test email from TherapyLink. No appointment was changed.",
        )
        self.assertIn("SMTP accepted", output)
        run.assert_not_called()

    def test_test_email_warns_when_message_was_only_saved_to_outbox(self):
        with mock.patch.object(main, "EmailService") as email_service:
            email_service.return_value.send.return_value = "outbox"
            output = self.run_main(["--test-email", "tester@example.com"])

        self.assertIn("was not delivered", output)
        self.assertNotIn("SMTP accepted", output)

    def test_damaged_record_during_login_shows_a_message(self):
        with open(os.path.join(self.folder.name, "users.json"), "w") as file:
            json.dump([{"id": 1, "username": "admin"}], file)
        output = self.run_main([], ["admin", "", "q"])
        self.assertIn("[x]", output)
        self.assertIn("missing or invalid fields", output)
        self.assertIn("Bye.", output)

    def test_admin_email_prompt_retries_and_enter_keeps_the_current_address(self):
        session = AuthService(self.repo).login("admin", "")
        users = AdminService(self.repo, session).list_users()
        patient_choice = next(
            str(number) for number, user in enumerate(users, start=1)
            if user.username == "patient1"
        )
        for retry, expected_email in (
            ("", "alice.smith@example.com"),
            ("alice.new@example.com", "alice.new@example.com"),
        ):
            with self.subTest(retry=retry):
                answers = [
                    "admin", "", "2", patient_choice, "", "", "BEN.JONES@EXAMPLE.COM",
                    retry, "", "", "0", "q",
                ]
                output = self.run_main([], answers)
                self.assertIn("[!] This email address is already used by another account.", output)
                self.assertEqual(self.repo.get_user_by_username("patient1")["email"], expected_email)

    def test_register_from_the_login_prompt(self):
        answers = [
            "r",
            "1",
            "Ivy",
            "Lee",
            "BEN.JONES@EXAMPLE.COM",
            "ivy.lee@example.com",
            "sam.lee@example.com",
            "1,2",
            "secret",
            "q",
        ]
        output = self.run_main([], answers)
        self.assertIn("[!] This email address is already used by another account.", output)
        self.assertIn("Your username is patient9", output)
        record = self.repo.get_user_by_username("patient9")
        self.assertEqual(record["email"], "ivy.lee@example.com")
        self.assertEqual(record["conditions"], ["Anxiety", "Depression"])
        self.assertEqual(record["password"], "secret")
        registration = self.repo.get_all("audit_log")[-1]
        self.assertEqual(registration["actor"], "Ivy Lee (patient9)")
        self.assertEqual(registration["record_id"], record["id"])
        self.assertNotIn("secret", str(registration))

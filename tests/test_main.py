"""Saved-data failures and reset confirmation."""

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

import main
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
        with (mock.patch.object(main, "DATA_FOLDER", self.folder.name),
              mock.patch("sys.argv", ["main.py", *args]),
              mock.patch("builtins.input", side_effect=answers),
              redirect_stdout(output)):
            main.main()
        return output.getvalue()

    def test_reset_requires_explicit_confirmation(self):
        record = self.repo.get_user_by_username("admin")
        record["first_name"] = "Edited"
        self.repo.update("users", record)
        self.repo.add("assessments", {"patient_id": 5, "kind": "GAD7", "total": 0})
        assessments = self.repo.get_all("assessments")
        for answer in ("", "n", "q"):
            with self.subTest(answer=answer):
                output = self.run_main(["--reset"], [answer])
                self.assertIn("Nothing was changed", output)
                self.assertEqual(self.repo.get_user_by_username("admin")["first_name"], "Edited")
                self.assertEqual(self.repo.get_all("assessments"), assessments)

    def test_confirmed_reset_restores_demo_data(self):
        record = self.repo.get_user_by_username("admin")
        record["first_name"] = "Edited"
        self.repo.update("users", record)
        self.repo.add("moods", {"patient_id": 1, "level": 3})
        self.repo.add("assessments", {"patient_id": 5, "kind": "GAD7", "total": 0})
        output = self.run_main(["--reset"], ["yes"])
        self.assertIn("Demo data restored", output)
        self.assertEqual(self.repo.get_user_by_username("admin")["first_name"], "Sam")
        moods = self.repo.get_all("moods")
        self.assertEqual(len(moods), 7 * 30)
        self.assertTrue(all(mood.get("date") for mood in moods))
        self.assertEqual(self.repo.get_all("assessments"), [])
        self.assertFalse(os.path.exists(os.path.join(self.folder.name, "assessments.json")))

    def test_interrupted_reset_keeps_saved_data(self):
        before = self.repo.get_all("users")
        with self.assertRaises(EOFError):
            self.run_main(["--reset"], [EOFError()])
        self.assertEqual(self.repo.get_all("users"), before)

    def test_login_lists_accounts_by_role(self):
        output = self.run_main([], ["q"])
        self.assertIn("Administrator", output)
        self.assertIn("admin", output)
        self.assertIn("Sam Taylor", output)
        self.assertIn("MHWP (practitioner, not a patient)", output)
        self.assertIn("mhwp1", output)
        self.assertIn("Ben Jones", output)
        self.assertIn("Patient", output)
        self.assertIn("patient1", output)
        self.assertIn("Alice Smith", output)
        self.assertIn("MHWP: Ben Jones", output)
        self.assertIn("patient8", output)
        self.assertIn("no MHWP", output)
        self.assertIn("Bye.", output)

    def test_damaged_record_during_login_shows_a_message(self):
        with open(os.path.join(self.folder.name, "users.json"), "w") as file:
            json.dump([{"id": 1, "username": "admin"}], file)
        output = self.run_main([], ["admin", "", "q"])
        self.assertIn("[x]", output)
        self.assertIn("missing or invalid fields", output)
        self.assertIn("Bye.", output)

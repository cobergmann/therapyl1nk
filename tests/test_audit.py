import io
import os
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from app.cli.app import run
from app.services.admin import AdminService
from app.services.mhwp import MHWPService
from app.services.patient import PatientService
from app.storage.repository import Repository
from app.utils.dates import human
from app.utils.errors import DataFileError, PermissionDenied
from tests.base import RepoTestCase


class TestAuditLog(RepoTestCase):
    def test_service_writes_record_named_actors_without_record_contents(self):
        ben = MHWPService(self.repo, self.login("mhwp1"))
        alice = PatientService(self.repo, self.login("patient1"))
        ben.set_conditions(alice.user.id, ["Anxiety"])
        entry = alice.add_journal("Private journal text")

        reopened = Repository(self.repo.data_folder)
        admin = AdminService(reopened, self.login("admin"))
        journal, conditions = admin.audit_history()[:2]
        self.assertEqual(journal["actor"], "Alice Smith (patient1)")
        self.assertEqual(
            journal["description"],
            f"Added journal entry #{entry.id} for Alice Smith (patient1)",
        )
        self.assertEqual(conditions["actor"], "Ben Jones (mhwp1)")
        self.assertEqual(conditions["description"], "Updated conditions for Alice Smith (patient1)")
        self.assertNotIn("Anxiety", str(conditions))
        self.assertNotIn("Private journal text", str(journal))

    def test_cascade_deletion_records_related_records_under_the_admin(self):
        admin = AdminService(self.repo, self.login("admin"))
        hugo = self.login("patient8").user
        journal_id = self.repo.add("journals", {"patient_id": hugo.id, "text": "Private"})
        plan_id = self.repo.add("safety_plans", {"patient_id": hugo.id, "steps": []})
        before = len(admin.audit_history())

        admin.delete_user(hugo.id)

        history = admin.audit_history()
        deleted = history[:len(history) - before]
        self.assertEqual(
            [(entry["collection"], entry["record_id"]) for entry in deleted],
            [("users", hugo.id), ("safety_plans", plan_id), ("journals", journal_id)],
        )
        for entry in deleted:
            self.assertEqual(entry["actor"], "Sam Taylor (admin)")
            self.assertEqual(entry["operation"], "delete")
            self.assertIn("Hugo Silva", entry["description"])

        output = io.StringIO()
        with (patch("builtins.input", side_effect=["admin", "", "6", "0", "q"]),
              redirect_stdout(output)):
            run(self.repo)
        deletion_lines = [line for line in output.getvalue().splitlines() if "| Deleted " in line]
        self.assertEqual(len(deletion_lines), 1)
        self.assertIn("Deleted account for Hugo Silva (patient8)", deletion_lines[0])
        self.assertIn("safety plans 1", deletion_lines[0])
        self.assertIn("journals 1", deletion_lines[0])

    def test_failed_audit_write_restores_the_previous_data(self):
        admin = AdminService(self.repo, self.login("admin"))
        hugo = self.login("patient8").user
        ben = self.login("mhwp1").user
        original = admin.audit_history()

        def fail_audit_replace(source, destination):
            if Path(destination).name == "audit_log.json":
                raise PermissionError("Cannot write the audit log")
            return replace(source, destination)

        replace = os.replace
        with patch("app.storage.repository.os.replace", side_effect=fail_audit_replace):
            with self.assertRaisesRegex(DataFileError, "existing data was kept"):
                admin.allocate(hugo.id, ben.id)
        self.assertIsNone(self.repo.get("users", hugo.id)["mhwp_id"])
        self.assertEqual(admin.audit_history(), original)

    def test_admin_menu_shows_audit_entries(self):
        admin = AdminService(self.repo, self.login("admin"))
        hugo = self.login("patient8").user
        with patch("app.storage.audit.now_str", return_value="2026-11-21T14:20"):
            admin.allocate(hugo.id, self.login("mhwp1").user.id)
        with self.assertRaises(PermissionDenied):
            AdminService(self.repo, self.login("patient8"))

        output = io.StringIO()
        with (patch("builtins.input", side_effect=["admin", "", "6", "0", "q"]),
              redirect_stdout(output)):
            run(self.repo)

        shown = output.getvalue().split("AUDIT LOG (newest first)")[-1]
        timestamp = human(datetime(2026, 11, 21, 14, 20))
        self.assertIn(
            f"{timestamp} | Sam Taylor (admin) | Assigned Hugo Silva (patient8) to Ben Jones (mhwp1)",
            shown,
        )

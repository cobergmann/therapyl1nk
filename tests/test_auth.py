"""P1: the demo users and logging in.

Uses the folder tests/test_data, deleted after each test.
"""

import os
import unittest

from app.services.admin import AdminService
from app.services.auth import AuthService, Session
from app.storage.audit import AUDIT_LOG
from app.storage.repository import Repository
from app.storage.seed import (
    CANCELLED_APPOINTMENTS,
    CONFIRMED_APPOINTMENTS,
    HISTORY_WEEKS,
    JOURNALS,
    RECURRING_APPOINTMENTS,
    REQUESTED_APPOINTMENTS,
    create_demo_data,
)
from app.models.user import MHWP, Admin, Patient
from app.utils.errors import AlreadyExists, AuthError, DataFileError, PermissionDenied
from tests.base import RepoTestCase

TEST_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_data")
DEMO_USERNAMES = ["admin", "mhwp1", "mhwp2", "mhwp3", "patient1", "patient2", "patient3",
                  "patient4", "patient5", "patient6", "patient7", "patient8"]


class TestDemoDataAndLogin(unittest.TestCase):
    def setUp(self):
        self.repo = Repository(TEST_FOLDER)
        create_demo_data(self.repo)
        self.auth = AuthService(self.repo)

    def tearDown(self):
        self.repo.delete_all()
        os.rmdir(TEST_FOLDER)

    def test_every_demo_account_logs_in_with_an_empty_password(self):
        for username in DEMO_USERNAMES:
            session = self.auth.login(username, "")
            self.assertIsInstance(session, Session)
            self.assertEqual(session.user.username, username)
        self.assertEqual(self.auth.login("admin", "").user.role, "admin")
        self.assertEqual(self.auth.login("mhwp1", "").user.role, "mhwp")
        self.assertEqual(self.auth.login("patient1", "").user.role, "patient")

    def test_wrong_password_or_unknown_user(self):
        self.assertRaises(AuthError, self.auth.login, "patient1", "secret")
        self.assertRaises(AuthError, self.auth.login, "patient99", "")

    def test_username_ignores_capitals_and_spaces(self):
        self.assertEqual(self.auth.login(" Patient1 ", "").user.username, "patient1")

    def test_a_disabled_user_can_still_log_in(self):
        record = self.repo.get_user_by_username("patient3")
        record["is_disabled"] = True
        self.repo.update("users", record)
        self.assertEqual(self.auth.login("patient3", "").user.is_disabled, True)

    def test_patient8_has_no_mhwp_and_the_others_do(self):
        self.assertEqual(self.auth.login("patient8", "").user.mhwp_id, None)
        self.assertNotEqual(self.auth.login("patient1", "").user.mhwp_id, None)

    def test_demo_data_has_users_moods_appointments_and_journals(self):
        self.assertEqual(len(self.repo.get_all("users")), 12)
        self.assertEqual(len(self.repo.get_all("moods")), 7 * 30)
        self.assertEqual(
            len(self.repo.get_all("appointments")),
            len(CONFIRMED_APPOINTMENTS)
            + len(CANCELLED_APPOINTMENTS)
            + len(REQUESTED_APPOINTMENTS)
            + sum(
                HISTORY_WEEKS // every
                for _day, _hour, _username, every, _hours in RECURRING_APPOINTMENTS
            ),
        )
        self.assertEqual(
            len(self.repo.get_all("journals")),
            sum(len(entries) for entries in JOURNALS.values()),
        )
        for collection in ["assessments", "email_log", "audit_log"]:
            self.assertEqual(self.repo.get_all(collection), [])

    def test_missing_user_fields_raise_a_data_error(self):
        for field in ("password", "role", "first_name", "email"):
            with self.subTest(field=field):
                record = self.repo.get_user_by_username("admin")
                saved = record.pop(field)
                self.repo.update("users", record)
                self.assertRaises(DataFileError, self.auth.login, "admin", "")
                record[field] = saved
                self.repo.update("users", record)

    def test_invalid_user_field_types_raise_a_data_error(self):
        record = self.repo.get_user_by_username("admin")
        record["first_name"] = None
        self.repo.update("users", record)
        self.assertRaises(DataFileError, self.auth.login, "admin", "")

    def test_invalid_patient_fields_raise_a_data_error(self):
        for field, invalid in (("conditions", None), ("notes", ["not a note"]), ("mhwp_id", "2")):
            with self.subTest(field=field):
                record = self.repo.get_user_by_username("patient1")
                saved = record[field]
                record[field] = invalid
                self.repo.update("users", record)
                self.assertRaises(DataFileError, self.auth.login, "patient1", "")
                record[field] = saved
                self.repo.update("users", record)


class TestRegister(RepoTestCase):
    def test_new_patient_gets_the_next_username_and_can_log_in(self):
        user = self.auth.register(Patient("", "Ivy", "Lee", "ivy.lee@example.com", "sam.lee@example.com"))
        self.assertEqual(user.username, "patient9")
        self.assertEqual(self.login("patient9").user.id, user.id)

    def test_new_mhwp_gets_the_next_username(self):
        user = self.auth.register(MHWP("", "Ann", "Kim", "ann.kim@example.com", "Counselling"))
        self.assertEqual(user.username, "mhwp4")

    def test_duplicate_account_email_is_rejected_without_consuming_a_username(self):
        user = Patient("", "Ivy", "Lee", " BEN.JONES@EXAMPLE.COM ", "sam.lee@example.com")
        with self.assertRaises(AlreadyExists):
            self.auth.register(user)
        self.assertIsNone(self.repo.get_user_by_username("patient9"))
        self.assertEqual(self.repo.get_all(AUDIT_LOG), [])

        user.email = "ivy.lee@example.com"
        self.assertEqual(self.auth.register(user).username, "patient9")

    def test_registration_does_not_reuse_deleted_usernames_after_reopening(self):
        admin = AdminService(self.repo, self.login("admin"))
        cases = [
            ("patient8", Patient("", "Ivy", "Lee", "ivy.lee@example.com", "sam.lee@example.com"), "patient9"),
            ("mhwp3", MHWP("", "Ann", "Kim", "ann.kim@example.com", "Counselling"), "mhwp4"),
        ]
        for deleted, new_user, expected in cases:
            with self.subTest(username=deleted):
                admin.delete_user(self.repo.get_user_by_username(deleted)["id"])
                reopened = AuthService(Repository(self.repo.data_folder))
                self.assertEqual(reopened.register(new_user).username, expected)
                self.assertIsNone(self.repo.get_user_by_username(deleted))

    def test_registration_reserves_usernames_in_older_audit_entries(self):
        admin = AdminService(self.repo, self.login("admin"))
        admin.delete_user(self.repo.get_user_by_username("patient8")["id"])
        entries = self.repo.get_all(AUDIT_LOG)
        self.assertEqual(entries[-1].pop("username"), "patient8")
        self.repo._write(AUDIT_LOG, entries)

        user = Patient("", "Ivy", "Lee", "ivy.lee@example.com", "sam.lee@example.com")
        self.assertEqual(self.auth.register(user).username, "patient9")

    def test_password_is_kept(self):
        user = Patient("", "Ivy", "Lee", "ivy.lee@example.com", "sam.lee@example.com", password="secret")
        self.auth.register(user)
        self.assertEqual(self.auth.login("patient9", "secret").user.id, user.id)
        self.assertRaises(AuthError, self.auth.login, "patient9", "")

    def test_admin_cannot_register(self):
        self.assertRaises(PermissionDenied, self.auth.register, Admin("", "Al", "Bo", "al.bo@example.com"))

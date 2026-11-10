"""P1: login and logout (services/auth.py)."""

from app.models.user import MHWP, Admin, Patient
from app.utils.constants import Collection
from app.utils.errors import AuthError, NotFound
from tests.base import ServiceTestCase


class TestLogin(ServiceTestCase):
    def test_every_demo_account_logs_in_with_an_empty_password(self):
        expected = {"admin": Admin}
        expected.update({f"mhwp{n}": MHWP for n in range(1, 4)})
        expected.update({f"patient{n}": Patient for n in range(1, 9)})
        for username, user_class in expected.items():
            with self.subTest(username=username):
                session = self.auth.login(username, "")
                self.assertIsInstance(session.user, user_class)
                self.assertEqual(session.user.username, username)

    def test_username_ignores_case_and_spaces(self):
        self.assertEqual(self.auth.login("  Patient1 ", "").user.username, "patient1")

    def test_wrong_password_or_unknown_user(self):
        for username, password in (("patient1", "secret"), ("patient99", ""), ("", "")):
            with self.subTest(username=username), self.assertRaises(AuthError):
                self.auth.login(username, password)

    def test_password_must_match_exactly(self):
        record = self.repo.get_user_by_username("mhwp1")
        record["password"] = "Pa55"
        self.repo.update(Collection.USERS, record)
        with self.assertRaises(AuthError):
            self.auth.login("mhwp1", "pa55")
        self.assertEqual(self.auth.login("mhwp1", "Pa55").user.username, "mhwp1")

    def test_disabled_user_can_still_log_in(self):
        self.set_disabled("patient3")
        self.assertTrue(self.login("patient3").user.is_disabled)

    def test_refresh_reloads_the_user(self):
        session = self.login("patient1")
        record = self.repo.get_user_by_username("patient1")
        record["first_name"] = "Alicia"
        self.repo.update(Collection.USERS, record)
        self.auth.refresh(session)
        self.assertEqual(session.user.first_name, "Alicia")

    def test_refresh_after_delete_raises_not_found(self):
        session = self.login("patient1")
        self.repo.delete_user_cascade(session.user.id)
        with self.assertRaises(NotFound):
            self.auth.refresh(session)

    def test_logins_and_logouts_are_logged(self):
        with self.assertLogs("app.services.auth", level="INFO") as logs:
            session = self.login("admin")
            self.auth.logout(session)
        self.assertEqual(len(logs.output), 2)
        self.assertIn("admin logged out", logs.output[1])

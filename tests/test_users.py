"""P1: A-b (edit a user's details) and A-c (delete a user, with cascade).

Until P2 has written validators.py, these tests use simple stand-in validators.
When P2 is done: delete the @todo on test_with_the_real_validators, and the
stand-ins can go.
"""

import io
from contextlib import redirect_stdout
from unittest import mock

from app.cli import users_menu
from app.cli.app import build_services
from app.cli.prompts import Back, LogOut
from app.services.users import UserService
from app.utils import validators
from app.utils.constants import Collection, Role
from app.utils.errors import NotFound, PermissionDenied, ValidationError
from tests.base import ServiceTestCase, todo


def stand_in_validators():
    """Simple validators for these tests: names are stripped, emails lower-cased."""
    return (mock.patch.object(validators, "validate_name", side_effect=lambda text: text.strip()),
            mock.patch.object(validators, "validate_email", side_effect=lambda text: text.strip().lower()),
            mock.patch.object(validators, "validate_text", side_effect=lambda text, max_len: text.strip()))


class UserServiceTestCase(ServiceTestCase):
    def setUp(self):
        super().setUp()
        self.users = UserService(self.repo, self.login("admin"))

    def service_for(self, username: str) -> UserService:
        return UserService(self.repo, self.login(username))

    def use_stand_in_validators(self) -> None:
        for patcher in stand_in_validators():
            patcher.start()
            self.addCleanup(patcher.stop)


class TestListing(UserServiceTestCase):
    def test_admins_then_mhwps_then_patients(self):
        names = [user.username for user in self.users.list_users()]
        self.assertEqual(names, ["admin", "mhwp1", "mhwp2", "mhwp3"] + [f"patient{n}" for n in range(1, 9)])
        self.assertEqual(len(self.users.list_users(Role.MHWP)), 3)

    def test_only_the_admin_may_list_edit_or_delete(self):
        as_patient = self.service_for("patient1")
        mhwp_id = self.user_id("mhwp1")
        for call in (lambda: as_patient.list_users(),
                     lambda: as_patient.edit_user(mhwp_id, first_name="X"),
                     lambda: as_patient.delete_user(mhwp_id)):
            with self.assertRaises(PermissionDenied):
                call()

    def test_get_a_missing_user(self):
        with self.assertRaises(NotFound):
            self.users.get_user(999)

    def test_editable_fields_depend_on_the_role(self):
        patient = self.users.get_user(self.user_id("patient1"))
        mhwp = self.users.get_user(self.user_id("mhwp1"))
        self.assertIn("emergency_email", self.users.editable_fields(patient))
        self.assertIn("specialisation", self.users.editable_fields(mhwp))
        self.assertNotIn("username", self.users.editable_fields(patient))


class TestEditUser(UserServiceTestCase):
    def test_every_change_is_validated_and_saved(self):
        self.use_stand_in_validators()
        user = self.users.edit_user(self.user_id("patient1"), first_name=" Alicia ",
                                    email="ALICIA@Example.com", emergency_email="Mum@Example.com")
        self.assertEqual((user.first_name, user.email, user.emergency_email),
                         ("Alicia", "alicia@example.com", "mum@example.com"))
        saved = self.repo.get_user_by_username("patient1")
        self.assertEqual((saved["first_name"], saved["email"]), ("Alicia", "alicia@example.com"))
        self.assertEqual(saved["conditions"], ["Anxiety"])   # untouched fields stay as they were

    def test_mhwp_specialisation(self):
        self.use_stand_in_validators()
        mhwp = self.users.edit_user(self.user_id("mhwp2"), specialisation="Family therapy")
        self.assertEqual(mhwp.specialisation, "Family therapy")

    def test_a_validation_error_saves_nothing(self):
        def reject(text):
            raise ValidationError("That doesn't look like an email address.")
        with mock.patch.object(validators, "validate_name", side_effect=lambda text: text), \
                mock.patch.object(validators, "validate_email", side_effect=reject):
            with self.assertRaises(ValidationError):
                self.users.edit_user(self.user_id("patient1"), first_name="Alicia", email="nope")
        self.assertEqual(self.repo.get_user_by_username("patient1")["first_name"], "Alice")

    def test_username_and_role_never_change(self):
        for change in ({"username": "hacker"}, {"role": Role.ADMIN}):
            with self.subTest(change=change), self.assertRaises(ValidationError):
                self.users.edit_user(self.user_id("patient1"), **change)

    def test_fields_of_another_role_are_refused(self):
        with self.assertRaises(ValidationError):
            self.users.edit_user(self.user_id("mhwp1"), emergency_email="a@example.com")

    def test_admin_accounts_cannot_be_edited(self):
        with self.assertRaises(PermissionDenied):
            self.users.edit_user(self.user_id("admin"), first_name="Root")

    def test_nothing_to_change_returns_the_user_as_it_is(self):
        self.assertEqual(self.users.edit_user(self.user_id("patient1"), first_name=None).first_name, "Alice")

    def test_a_disabled_admin_cannot_edit(self):
        self.set_disabled("admin")
        with self.assertRaises(PermissionDenied):
            self.service_for("admin").edit_user(self.user_id("patient1"), first_name="Alicia")

    @todo("P2")
    def test_with_the_real_validators(self):
        mhwp = self.users.edit_user(self.user_id("mhwp2"), last_name="Shah-Patel",
                                    email=" Priya.Shah@Example.com ")
        self.assertEqual((mhwp.last_name, mhwp.email), ("Shah-Patel", "priya.shah@example.com"))
        for bad in ({"first_name": "R2D2"}, {"email": "not-an-email"}):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                self.users.edit_user(self.user_id("patient1"), **bad)


class TestDeleteUser(UserServiceTestCase):
    def test_deleting_a_patient_removes_their_records(self):
        alice = self.user_id("patient1")
        impact = self.users.deletion_impact(alice)
        self.assertGreater(impact["moods"], 0)
        self.assertEqual(self.users.delete_user(alice), impact)
        self.assertIsNone(self.repo.get_user_by_username("patient1"))
        for collection in (Collection.APPOINTMENTS, Collection.MOODS, Collection.JOURNALS):
            self.assertEqual(self.repo.find(collection, patient_id=alice), [])

    def test_deleting_an_mhwp_unallocates_their_patients(self):
        ben = self.user_id("mhwp1")
        impact = self.users.deletion_impact(ben)
        self.assertEqual(impact["patients_unallocated"], 3)
        self.assertEqual(self.users.delete_user(ben), impact)
        self.assertEqual(self.repo.find(Collection.USERS, mhwp_id=ben), [])
        self.assertEqual(self.repo.find(Collection.APPOINTMENTS, mhwp_id=ben), [])
        self.assertIsNotNone(self.repo.get_user_by_username("patient1"))

    def test_admin_accounts_cannot_be_deleted(self):
        with self.assertRaises(PermissionDenied):
            self.users.delete_user(self.user_id("admin"))

    def test_deleting_a_missing_user(self):
        with self.assertRaises(NotFound):
            self.users.delete_user(999)

    def test_a_disabled_admin_cannot_delete(self):
        self.set_disabled("admin")
        with self.assertRaises(PermissionDenied):
            self.service_for("admin").delete_user(self.user_id("patient1"))


class TestUsersMenu(ServiceTestCase):
    """The A-b / A-c screens. The pick list is mhwp1-3 (1-3) then patient1-8 (4-11)."""

    def setUp(self):
        super().setUp()
        self.session = self.login("admin")
        self.s = build_services(self.repo, self.session, self.data_dir)

    def run_action(self, action, *lines) -> str:
        out = io.StringIO()
        with mock.patch("builtins.input", side_effect=list(lines)), redirect_stdout(out):
            action(self.session, self.s)
        return out.getvalue()

    def test_delete_asks_twice_then_deletes(self):
        out = self.run_action(users_menu.action_delete_user, "11", "y", "patient8")
        self.assertIn("Deleted patient8", out)
        self.assertIsNone(self.repo.get_user_by_username("patient8"))

    def test_delete_is_cancelled_by_no_or_a_wrong_username(self):
        self.assertIn("Nothing was deleted", self.run_action(users_menu.action_delete_user, "11", "n"))
        self.assertIn("did not match", self.run_action(users_menu.action_delete_user, "11", "y", "patient7"))
        self.assertIsNotNone(self.repo.get_user_by_username("patient8"))

    def test_delete_shows_what_goes_with_an_mhwp(self):
        out = self.run_action(users_menu.action_delete_user, "1", "n")
        self.assertIn("3 patients will have no MHWP", out)

    def test_edit_saves_only_what_changed(self):
        with stand_in_validators()[0], stand_in_validators()[1]:
            out = self.run_action(users_menu.action_edit_user, "4", "Alicia", "", "", "")
        self.assertIn("Saved patient1", out)
        saved = self.repo.get_user_by_username("patient1")
        self.assertEqual((saved["first_name"], saved["last_name"]), ("Alicia", "Smith"))

    def test_edit_with_no_changes(self):
        self.assertIn("Nothing changed", self.run_action(users_menu.action_edit_user, "4", "", "", "", ""))

    def test_b_goes_back_and_q_logs_out_without_saving(self):
        for key, leaves_with in (("b", Back), ("q", LogOut)):
            with self.subTest(key=key), stand_in_validators()[0], self.assertRaises(leaves_with):
                self.run_action(users_menu.action_edit_user, "4", "Alicia", key)
        self.assertEqual(self.repo.get_user_by_username("patient1")["first_name"], "Alice")

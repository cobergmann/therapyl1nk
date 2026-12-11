"""P2: admin services."""

from tests.base import RepoTestCase
from app.utils.errors import AlreadyExists, NotFound, PermissionDenied, ValidationError
from app.services.admin import AdminService


class AdminTestCase(RepoTestCase):
    def setUp(self):
        super().setUp()
        self.admin = AdminService(self.repo, self.login("admin"))


class TestPermissionGuard(RepoTestCase):
    def test_non_admin_user_is_denied(self):
        self.assertRaises(
            PermissionDenied, AdminService, self.repo, self.login("patient1")
        )


class TestListing(AdminTestCase):

    def test_disabled_patient_is_listed(self):
        patient_count = len(self.admin.list_patients())
        patient = self.repo.get_user_by_username("patient1")
        patient["is_disabled"] = True
        self.repo.update("users", patient)
        self.assertEqual(len(self.admin.list_patients()), patient_count)

    def test_disabled_mhwp_is_listed(self):
        mhwp_count = len(self.admin.list_mhwps())
        mhwp = self.repo.get_user_by_username("mhwp1")
        mhwp["is_disabled"] = True
        self.repo.update("users", mhwp)
        self.assertEqual(len(self.admin.list_mhwps()), mhwp_count)


class TestAllocate(AdminTestCase):

    def test_new_mhwp_is_updated(self):
        patient_id = self.repo.get_user_by_username("patient1")["id"]
        mhwp_id = self.repo.get_user_by_username("mhwp1")["id"]
        self.admin.allocate(patient_id, mhwp_id)
        new_mhwp_id = self.repo.get_user_by_username("patient1")["mhwp_id"]
        self.assertEqual(new_mhwp_id, mhwp_id)

    def test_wrong_patient_id_is_rejected(self):
        mhwp_id = self.repo.get_user_by_username("mhwp1")["id"]
        self.assertRaises(NotFound, self.admin.allocate, 9999, mhwp_id)

    def test_wrong_mhwp_id_is_rejected(self):
        patient_id = self.repo.get_user_by_username("patient1")["id"]
        self.assertRaises(NotFound, self.admin.allocate, patient_id, 9999)

    def test_wrong_role_is_rejected(self):
        patient_id = self.repo.get_user_by_username("patient1")["id"]
        mhwp_id = self.repo.get_user_by_username("mhwp1")["id"]
        for bad in [patient_id, mhwp_id]:
            with self.subTest(name=bad):
                self.assertRaises(NotFound, self.admin.allocate, bad, bad)


class TestEditUser(AdminTestCase):

    def test_duplicate_email_rejects_the_whole_edit(self):
        patient = self.repo.get_user_by_username("patient1")
        with self.assertRaises(AlreadyExists):
            self.admin.edit_user(patient["id"], first_name="Alicia", email=" BEN.JONES@EXAMPLE.COM ")
        self.assertEqual(self.repo.get("users", patient["id"]), patient)

        updated = self.admin.edit_user(patient["id"], first_name="Alicia", email=patient["email"].upper())
        self.assertEqual(updated.first_name, "Alicia")
        self.assertEqual(updated.email, patient["email"])

    def test_unknown_id_is_rejected(self):
        self.assertRaises(NotFound, self.admin.edit_user, 9999, name="Helga")

    def test_unknown_field_is_rejected(self):
        mhwp_id = self.repo.get_user_by_username("mhwp1")["id"]
        self.assertRaises(ValidationError, self.admin.edit_user, mhwp_id, age=27)

    def test_unrelated_field_is_rejected(self):
        mhwp_id = self.repo.get_user_by_username("mhwp1")["id"]
        self.assertRaises(
            ValidationError, self.admin.edit_user, mhwp_id, conditions="Stress"
        )

    def test_invalid_name_is_rejected(self):
        mhwp_id = self.repo.get_user_by_username("mhwp1")["id"]
        self.assertRaises(
            ValidationError, self.admin.edit_user, mhwp_id, first_name="C0nrad"
        )


class TestSetDisabled(AdminTestCase):

    def test_user_is_disabled_and_enabled(self):
        username = "patient1"
        user_id = self.repo.get_user_by_username(username)["id"]
        self.admin.set_disabled(user_id, True)
        self.assertEqual(self.repo.get_user_by_username(username)["is_disabled"], True)
        self.admin.set_disabled(user_id, False)
        self.assertEqual(self.repo.get_user_by_username(username)["is_disabled"], False)

    def test_wrong_user_id_is_rejected(self):
        self.assertRaises(NotFound, self.admin.set_disabled, 9999, True)

    def test_an_admin_user_is_not_disabled(self):
        username = "admin"
        user_id = self.repo.get_user_by_username(username)["id"]
        self.assertRaises(ValidationError, self.admin.set_disabled, user_id, True)

    def test_a_disabled_user_is_denied_writes(self):
        self.admin.user.is_disabled = True
        username = "patient1"
        user_id = self.repo.get_user_by_username(username)["id"]
        self.assertRaises(PermissionDenied, self.admin.set_disabled, user_id, True)


class TestDeleteUser(AdminTestCase):

    def test_patient_is_deleted(self):
        patient_id = self.repo.get_user_by_username("patient1")["id"]
        self.admin.delete_user(patient_id)
        self.assertIsNone(self.repo.get("users", patient_id))

    def test_mhwp_is_deleted_and_patients_unallocated(self):
        mhwp_id = self.repo.get_user_by_username("mhwp1")["id"]
        self.admin.delete_user(mhwp_id)
        self.assertIsNone(self.repo.get("users", mhwp_id))
        self.assertEqual(self.repo.find("users", mhwp_id=mhwp_id), [])

    def test_admin_deletion_gives_a_specific_error(self):
        admin_id = self.repo.get_user_by_username("admin")["id"]
        with self.assertRaises(ValidationError) as error:
            self.admin.delete_user(admin_id)
        self.assertEqual(str(error.exception), "An admin user cannot be deleted.")
        self.assertIsNotNone(self.repo.get("users", admin_id))

    def test_unknown_id_raises_not_found(self):
        self.assertRaises(NotFound, self.admin.delete_user, 9999)

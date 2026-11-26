"""P2: admin services."""

from tests.base import RepoTestCase
from app.utils.errors import NotFound, PermissionDenied, ValidationError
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

    def test_wrong_patient_id_raises(self):
        mhwp_id = self.repo.get_user_by_username("mhwp1")["id"]
        self.assertRaises(NotFound, self.admin.allocate, 9999, mhwp_id)

    def test_wrong_mhwp_id_raises(self):
        patient_id = self.repo.get_user_by_username("patient1")["id"]
        self.assertRaises(NotFound, self.admin.allocate, patient_id, 9999)

    def test_wrong_role_raises(self):
        patient_id = self.repo.get_user_by_username("patient1")["id"]
        mhwp_id = self.repo.get_user_by_username("mhwp1")["id"]
        for bad in [patient_id, mhwp_id]:
            with self.subTest(name=bad):
                self.assertRaises(NotFound, self.admin.allocate, bad, bad)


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

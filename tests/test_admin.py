"""P2: A-a allocate and A-d disable (services/admin.py)."""

from app.services.admin import AdminService
from app.utils.errors import AlreadyExists, AppError, NotFound, PermissionDenied
from tests.base import ServiceTestCase, todo


class TestAdminService(ServiceTestCase):
    def setUp(self):
        super().setUp()
        self.admin = AdminService(self.repo, self.login("admin"))

    @todo("P2")
    def test_lists(self):
        self.assertEqual([p.username for p in self.admin.list_patients()],
                         [f"patient{n}" for n in range(1, 9)])
        self.assertEqual([m.username for m in self.admin.list_mhwps()], ["mhwp1", "mhwp2", "mhwp3"])

    @todo("P2")
    def test_allocate_an_unallocated_patient(self):
        patient = self.admin.allocate(self.user_id("patient8"), self.user_id("mhwp2"))
        self.assertEqual(patient.mhwp_id, self.user_id("mhwp2"))
        self.assertEqual(self.repo.get_user_by_username("patient8")["mhwp_id"], self.user_id("mhwp2"))

    @todo("P2")
    def test_move_a_patient_to_another_mhwp(self):
        self.admin.allocate(self.user_id("patient1"), self.user_id("mhwp3"))
        self.assertEqual(self.repo.get_user_by_username("patient1")["mhwp_id"], self.user_id("mhwp3"))

    @todo("P2")
    def test_the_same_allocation_again_raises_already_exists(self):
        with self.assertRaises(AlreadyExists):
            self.admin.allocate(self.user_id("patient1"), self.user_id("mhwp1"))

    @todo("P2")
    def test_wrong_kinds_of_user_are_refused(self):
        with self.assertRaises(AppError):
            self.admin.allocate(self.user_id("mhwp1"), self.user_id("mhwp2"))
        with self.assertRaises(AppError):
            self.admin.allocate(self.user_id("patient1"), self.user_id("patient2"))
        with self.assertRaises(NotFound):
            self.admin.allocate(999, self.user_id("mhwp1"))

    @todo("P2")
    def test_disable_and_enable(self):
        self.admin.set_disabled(self.user_id("patient3"), True)
        self.assertTrue(self.repo.get_user_by_username("patient3")["is_disabled"])
        self.assertTrue(self.login("patient3").user.is_disabled)   # can still log in
        self.admin.set_disabled(self.user_id("patient3"), False)
        self.assertFalse(self.repo.get_user_by_username("patient3")["is_disabled"])

    @todo("P2")
    def test_admin_accounts_cannot_be_disabled(self):
        with self.assertRaises(PermissionDenied):
            self.admin.set_disabled(self.user_id("admin"), True)

    @todo("P2")
    def test_only_the_admin(self):
        as_patient = AdminService(self.repo, self.login("patient1"))
        with self.assertRaises(PermissionDenied):
            as_patient.allocate(self.user_id("patient8"), self.user_id("mhwp1"))

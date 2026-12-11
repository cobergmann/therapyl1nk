"""P2: admin services."""

from datetime import datetime, timedelta

from tests.base import RepoTestCase
from app.models.appointment import Appointment
from app.utils.dates import datetime_to_str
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
        mhwp_id = self.repo.get_user_by_username("mhwp2")["id"]
        self.admin.allocate(patient_id, mhwp_id)
        new_mhwp_id = self.repo.get_user_by_username("patient1")["mhwp_id"]
        self.assertEqual(new_mhwp_id, mhwp_id)

    def test_current_mhwp_is_not_reallocated(self):
        patient = self.repo.get_user_by_username("patient1")
        returned = self.admin.allocate(patient["id"], patient["mhwp_id"])
        self.assertEqual(returned.mhwp_id, patient["mhwp_id"])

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


class TestAllocateCancelsAppointments(AdminTestCase):
    """Reallocating a patient cancels their appointments with the old MHWP."""

    REASON = "The patient has been reallocated"

    def setUp(self):
        super().setUp()
        self.patient_id = self.repo.get_user_by_username("patient1")["id"]
        self.old_mhwp_id = self.repo.get_user_by_username("mhwp1")["id"]
        self.new_mhwp_id = self.repo.get_user_by_username("mhwp2")["id"]

    def add_appointment(self, mhwp_id, days_from_now, status="REQUESTED", **fields):
        start = datetime.now() + timedelta(days=days_from_now)
        appointment = Appointment(
            patient_id=self.patient_id,
            mhwp_id=mhwp_id,
            start=datetime_to_str(start),
            end=datetime_to_str(start + timedelta(hours=1)),
            status=status,
            **fields,
        )
        return self.repo.add("appointments", appointment.to_dict())

    def test_future_appointments_with_the_old_mhwp_are_cancelled(self):
        requested_id = self.add_appointment(self.old_mhwp_id, 7)
        confirmed_id = self.add_appointment(self.old_mhwp_id, 8, status="CONFIRMED")

        self.admin.allocate(self.patient_id, self.new_mhwp_id)

        for appointment_id in [requested_id, confirmed_id]:
            with self.subTest(appointment_id=appointment_id):
                saved = self.repo.get("appointments", appointment_id)
                self.assertEqual(saved["status"], "CANCELLED")
                self.assertEqual(saved["reason"], self.REASON)
                self.assertEqual(saved["cancelled_by"], self.admin.user.id)
                self.assertIsNotNone(saved["cancelled_at"])

    def test_past_appointment_is_not_cancelled(self):
        appointment_id = self.add_appointment(self.old_mhwp_id, -7, status="CONFIRMED")

        self.admin.allocate(self.patient_id, self.new_mhwp_id)

        saved = self.repo.get("appointments", appointment_id)
        self.assertEqual(saved["status"], "CONFIRMED")

    def test_cancelled_appointment_is_not_cancelled_again(self):
        appointment_id = self.add_appointment(
            self.old_mhwp_id, 7, status="CANCELLED", reason="Double booked"
        )

        self.admin.allocate(self.patient_id, self.new_mhwp_id)

        saved = self.repo.get("appointments", appointment_id)
        self.assertEqual(saved["status"], "CANCELLED")
        self.assertEqual(saved["reason"], "Double booked")

    def test_appointment_with_another_mhwp_is_not_cancelled(self):
        other_mhwp_id = self.repo.get_user_by_username("mhwp3")["id"]
        appointment_id = self.add_appointment(other_mhwp_id, 7)

        self.admin.allocate(self.patient_id, self.new_mhwp_id)

        saved = self.repo.get("appointments", appointment_id)
        self.assertEqual(saved["status"], "REQUESTED")

    def test_appointments_are_kept_when_the_mhwp_is_unchanged(self):
        appointment_id = self.add_appointment(self.old_mhwp_id, 7)

        self.admin.allocate(self.patient_id, self.old_mhwp_id)

        saved = self.repo.get("appointments", appointment_id)
        self.assertEqual(saved["status"], "REQUESTED")

    def test_wrong_mhwp_id_cancels_nothing(self):
        appointment_id = self.add_appointment(self.old_mhwp_id, 7)

        self.assertRaises(NotFound, self.admin.allocate, self.patient_id, 9999)

        saved = self.repo.get("appointments", appointment_id)
        self.assertEqual(saved["status"], "REQUESTED")
        self.assertEqual(
            self.repo.get("users", self.patient_id)["mhwp_id"], self.old_mhwp_id
        )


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

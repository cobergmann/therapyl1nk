from app.services.mhwp import MHWPService
from app.utils.errors import PermissionDenied, ValidationError
from tests.base import RepoTestCase


class MHWPServiceTests(RepoTestCase):
    def setUp(self):
        super().setUp()
        self.session = self.login("mhwp1")
        self.service = MHWPService(self.repo, self.session)
        self.patient = self.repo.get_user_by_username("patient1")

    def test_lists_only_assigned_patients(self):
        patients = self.service.my_patients()

        self.assertTrue(patients)
        self.assertTrue(all(patient.mhwp_id == self.session.user.id for patient in patients))
        self.assertNotIn("patient4", [patient.username for patient in patients])

    def test_conditions_are_validated_and_persisted(self):
        updated = self.service.set_conditions(
            self.patient["id"], [" anxiety ", "Depression", "anxiety"]
        )

        self.assertEqual(updated.conditions, ["Anxiety", "Depression"])
        self.assertEqual(
            self.repo.get("users", self.patient["id"])["conditions"],
            ["Anxiety", "Depression"],
        )

    def test_conditions_can_be_cleared(self):
        self.service.set_conditions(self.patient["id"], ["Anxiety"])

        updated = self.service.set_conditions(self.patient["id"], [])

        self.assertEqual(updated.conditions, [])

    def test_adding_empty_conditions_does_not_clear_existing_conditions(self):
        self.service.set_conditions(self.patient["id"], ["Anxiety"])

        with self.assertRaises(ValidationError):
            self.service.add_conditions(self.patient["id"], [])

        updated = self.repo.get("users", self.patient["id"])
        self.assertEqual(updated["conditions"], ["Anxiety"])

    def test_invalid_condition_does_not_change_saved_record(self):
        before = self.repo.get("users", self.patient["id"])

        with self.assertRaises(ValidationError):
            self.service.set_conditions(self.patient["id"], ["Made-up condition"])

        self.assertEqual(self.repo.get("users", self.patient["id"]), before)

    def test_note_is_saved_with_date_and_author(self):
        updated = self.service.add_note(self.patient["id"], "  Follow-up planned.  ")

        note = updated.notes[-1]
        self.assertEqual(note["text"], "Follow-up planned.")
        self.assertEqual(note["author"], self.session.user.full_name())
        self.assertRegex(note["date"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertEqual(
            self.repo.get("users", self.patient["id"])["notes"][-1], note
        )

    def test_cannot_read_or_change_unassigned_patient(self):
        other_patient = self.repo.get_user_by_username("patient4")

        with self.assertRaises(PermissionDenied):
            self.service.record(other_patient["id"])
        with self.assertRaises(PermissionDenied):
            self.service.set_conditions(other_patient["id"], ["Anxiety"])

    def test_record_contains_patient_name_and_related_data(self):
        record = self.service.record(self.patient["id"])

        self.assertEqual(record["patient"]["full_name"], "Alice Smith")
        self.assertIsInstance(record["conditions"], list)
        self.assertIsInstance(record["notes"], list)
        self.assertIsInstance(record["recent_moods"], list)
        self.assertIsInstance(record["assessments"], list)

    def test_disabled_mhwp_can_read_but_cannot_write(self):
        self.session.user.is_disabled = True

        self.assertEqual(
            self.service.record(self.patient["id"])["patient"]["username"],
            "patient1",
        )
        with self.assertRaises(PermissionDenied):
            self.service.set_conditions(self.patient["id"], ["Anxiety"])
        with self.assertRaises(PermissionDenied):
            self.service.add_note(self.patient["id"], "Follow-up planned.")

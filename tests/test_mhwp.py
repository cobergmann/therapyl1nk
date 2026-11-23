
from base import RepoTestCase
from app.services.mhwp import MHWPService


class TestMHWPService(RepoTestCase):

    def setUp(self):
        super().setUp()

        # Log in as a practitioner.
        session = self.login("mhwp1")

        # Create our service using test data.
        self.service = MHWPService(self.repo, session)

    def test_my_patients(self):
        """Check that only allocated patients are returned."""

        patients = self.service.my_patients()

        for patient in patients:
            self.assertEqual(
                patient.mhwp_id,
                self.service.user.id
            )

    def test_add_note(self):
        """Check that a note is saved to a patient record."""

        patients = self.service.my_patients()
        self.assertTrue(patients, "No allocated test patients")

        patient = patients[0]

        self.service.add_note(
            patient.id,
            "Discussed patient's sleep routine."
        )

        saved = self.repo.get("users", patient.id)

        self.assertEqual(
            saved["notes"][-1]["text"],
            "Discussed patient's sleep routine."
        )

    def test_set_conditions(self):
        """Check that valid conditions are saved."""

        patients = self.service.my_patients()
        self.assertTrue(patients, "No allocated test patients")

        patient = patients[0]

        self.service.set_conditions(
            patient.id,
            ["Anxiety", "Insomnia"]
        )

        saved = self.repo.get("users", patient.id)

        self.assertEqual(
            saved["conditions"],
            ["Anxiety", "Insomnia"]
        )

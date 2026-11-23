from unittest.mock import patch

from app.services.patient import PatientService
from app.models.mood import MoodEntry
from app.models.user import Patient
from app.utils.errors import NotFound, PermissionDenied, ValidationError
from tests.base import RepoTestCase


class PatientServiceTestCase(RepoTestCase):
    def setUp(self):
        super().setUp()
        self.session = self.login("patient1")
        self.patient_service = PatientService(self.repo, self.session)


class TestPatientServiceInit(PatientServiceTestCase):
    def test_patient_session_is_accepted(self):
        self.assertIs(self.patient_service.repo, self.repo)
        self.assertIs(self.patient_service.session, self.session)
        self.assertIs(self.patient_service.user, self.session.user)

    def test_non_patient_sessions_are_rejected(self):
        for username in ("admin", "mhwp1"):
            with self.subTest(username=username):
                with self.assertRaises(PermissionDenied):
                    PatientService(self.repo, self.login(username))


class TestUpdateProfile(PatientServiceTestCase):
    def test_updates_supplied_fields_and_persists_them(self):
        before = self.repo.get("users", self.session.user.id)

        updated = self.patient_service.update_profile(
            first_name="  Alicia ",
            email="ALICIA.NEW@EXAMPLE.COM",
        )

        self.assertIsInstance(updated, Patient)
        self.assertEqual(updated.first_name, "Alicia")
        self.assertEqual(updated.email, "alicia.new@example.com")
        self.assertEqual(updated.last_name, before["last_name"])
        self.assertEqual(updated.emergency_email, before["emergency_email"])

        saved = self.repo.get("users", self.session.user.id)
        self.assertEqual(saved["first_name"], "Alicia")
        self.assertEqual(saved["email"], "alicia.new@example.com")
        self.assertEqual(self.session.user.first_name, "Alicia")
        self.assertEqual(self.session.user.email, "alicia.new@example.com")

    def test_invalid_values_do_not_partially_update_the_profile(self):
        cases = (
            {"first_name": "", "last_name": "Changed"},
            {"first_name": "Changed", "last_name": "Name2"},
            {"first_name": "Changed", "email": "not-an-email"},
            {"first_name": "Changed", "emergency_email": "not-an-email"},
        )

        for changes in cases:
            with self.subTest(changes=changes):
                before = self.repo.get("users", self.session.user.id)
                with self.assertRaises(ValidationError):
                    self.patient_service.update_profile(**changes)
                self.assertEqual(
                    self.repo.get("users", self.session.user.id),
                    before,
                )
                self.assertEqual(self.session.user.first_name, before["first_name"])

    def test_disabled_patient_cannot_update_profile(self):
        self.session.user.is_disabled = True

        with self.assertRaises(PermissionDenied):
            self.patient_service.update_profile(first_name="Alicia")

    def test_missing_patient_record_raises_not_found(self):
        self.repo.delete("users", self.session.user.id)

        with self.assertRaises(NotFound):
            self.patient_service.update_profile(first_name="Alicia")


class TestMoodToday(PatientServiceTestCase):
    def test_returns_none_when_no_mood_was_logged_today(self):
        with patch("app.services.patient.today_str", return_value="2026-11-23"):
            self.assertIsNone(self.patient_service.mood_today())

    def test_returns_latest_mood_for_this_patient_today(self):
        today = "2026-11-23"
        patient_id = self.session.user.id
        self.repo.add("moods", {
            "patient_id": patient_id,
            "date": today,
            "level": 2,
            "comment": "Earlier",
        })
        latest_id = self.repo.add("moods", {
            "patient_id": patient_id,
            "date": today,
            "level": 5,
            "comment": "Latest",
        })
        self.repo.add("moods", {
            "patient_id": patient_id,
            "date": "2026-11-22",
            "level": 1,
            "comment": "Yesterday",
        })
        self.repo.add("moods", {
            "patient_id": patient_id + 1,
            "date": today,
            "level": 3,
            "comment": "Another patient",
        })

        with patch("app.services.patient.today_str", return_value=today):
            mood = self.patient_service.mood_today()

        self.assertIsInstance(mood, MoodEntry)
        self.assertEqual(mood.id, latest_id)
        self.assertEqual(mood.level, 5)
        self.assertEqual(mood.comment, "Latest")
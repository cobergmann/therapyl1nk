from unittest.mock import patch

from app.services.patient import PatientService
from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.user import MHWP, Patient
from app.utils.errors import AlreadyExists, NotFound, PermissionDenied, ValidationError
from tests.base import RepoTestCase


class PatientServiceTestCase(RepoTestCase):
    def setUp(self):
        super().setUp()

        self.session = self.login("patient1")

        # Remove pre-seeded mood history and journal entries for this test
        # patient to keep patient service tests isolated.
        for mood in self.repo.find("moods", patient_id=self.session.user.id):
            self.repo.delete("moods", mood["id"])

        # clear seeded journals to keep tests isolated
        self.repo._save("journals", [])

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
    def test_patient_cannot_switch_to_another_accounts_email(self):
        before = self.repo.get("users", self.session.user.id)
        with self.assertRaises(AlreadyExists):
            self.patient_service.update_profile(first_name="Alicia", email="OMAR.HADDAD@EXAMPLE.COM")
        self.assertEqual(self.repo.get("users", self.session.user.id), before)
        self.assertEqual(self.session.user.email, before["email"])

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
        self.repo.add(
            "moods",
            {
                "patient_id": patient_id,
                "date": today,
                "level": 2,
                "comment": "Earlier",
            },
        )
        latest_id = self.repo.add(
            "moods",
            {
                "patient_id": patient_id,
                "date": today,
                "level": 5,
                "comment": "Latest",
            },
        )
        self.repo.add(
            "moods",
            {
                "patient_id": patient_id,
                "date": "2026-11-22",
                "level": 1,
                "comment": "Yesterday",
            },
        )
        self.repo.add(
            "moods",
            {
                "patient_id": patient_id + 1,
                "date": today,
                "level": 3,
                "comment": "Another patient",
            },
        )

        with patch("app.services.patient.today_str", return_value=today):
            mood = self.patient_service.mood_today()

        self.assertIsInstance(mood, MoodEntry)
        self.assertEqual(mood.id, latest_id)
        self.assertEqual(mood.level, 5)
        self.assertEqual(mood.comment, "Latest")


class TestLogMood(PatientServiceTestCase):
    def test_duplicate_mood_requires_overwrite(self):
        today = "2026-11-29"

        with patch("app.services.patient.today_str", return_value=today):
            first = self.patient_service.log_mood(3, "Okay")

            with self.assertRaises(AlreadyExists):
                self.patient_service.log_mood(5, "Better")

            updated = self.patient_service.log_mood(
                5,
                "Better",
                overwrite=True,
            )

        self.assertEqual(updated.id, first.id)
        self.assertEqual(updated.level, 5)
        self.assertEqual(updated.comment, "Better")

        records = self.repo.find("moods", patient_id=self.session.user.id)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["level"], 5)

    def test_invalid_mood_values_are_not_saved(self):
        with self.assertRaises(ValidationError):
            self.patient_service.log_mood(0)

        with self.assertRaises(ValidationError):
            self.patient_service.log_mood(3, "x" * 501)

        self.assertEqual(
            self.repo.find("moods", patient_id=self.session.user.id),
            [],
        )

    def test_disabled_patient_cannot_log_mood(self):
        self.session.user.is_disabled = True

        with self.assertRaises(PermissionDenied):
            self.patient_service.log_mood(3)


class TestListMoods(PatientServiceTestCase):
    def test_returns_patient_moods_in_range_newest_first(self):
        patient_id = self.session.user.id
        mood_ids = {}
        records = (
            ("2026-11-26", 1, "Too old"),
            ("2026-11-27", 2, "First day in range"),
            ("2026-11-29", 3, "Earlier today"),
            ("2026-11-29", 4, "Later today"),
            ("2026-11-30", 5, "Future"),
        )
        for date, level, comment in records:
            mood_ids[comment] = self.repo.add(
                "moods",
                {
                    "patient_id": patient_id,
                    "date": date,
                    "level": level,
                    "comment": comment,
                },
            )
        self.repo.add(
            "moods",
            {
                "patient_id": patient_id + 1,
                "date": "2026-11-29",
                "level": 6,
                "comment": "Another patient",
            },
        )

        with patch("app.services.patient.today_str", return_value="2026-11-29"):
            moods = self.patient_service.list_moods(days=3)

        self.assertEqual(
            [mood.id for mood in moods],
            [
                mood_ids["Later today"],
                mood_ids["Earlier today"],
                mood_ids["First day in range"],
            ],
        )
        self.assertTrue(all(mood.patient_id == patient_id for mood in moods))

    def test_days_must_be_positive(self):
        with self.assertRaises(ValidationError):
            self.patient_service.list_moods(days=0)


class TestJournals(PatientServiceTestCase):
    def test_add_journal_trims_and_persists_entry(self):
        timestamp = "2026-11-29T11:00"

        with patch("app.services.patient.now_str", return_value=timestamp):
            entry = self.patient_service.add_journal("  Today was difficult.  ")

        self.assertIsInstance(entry, JournalEntry)
        self.assertEqual(entry.patient_id, self.session.user.id)
        self.assertEqual(entry.timestamp, timestamp)
        self.assertEqual(entry.text, "Today was difficult.")
        self.assertEqual(self.repo.get("journals", entry.id), entry.to_dict())

    def test_add_journal_rejects_empty_or_oversized_text(self):
        for text in ("   ", "x" * 5001):
            with self.subTest(text_length=len(text)):
                with self.assertRaises(ValidationError):
                    self.patient_service.add_journal(text)

        self.assertEqual(
            self.repo.find("journals", patient_id=self.session.user.id),
            [],
        )

    def test_disabled_patient_cannot_add_journal(self):
        self.session.user.is_disabled = True

        with self.assertRaises(PermissionDenied):
            self.patient_service.add_journal("A journal entry")

    def test_list_journals_returns_only_this_patients_entries_newest_first(self):
        patient_id = self.session.user.id
        records = (
            ("2026-11-28T09:00", "Oldest"),
            ("2026-11-29T10:00", "Earlier"),
            ("2026-11-29T10:00", "Latest"),
        )
        expected_ids = []
        for timestamp, text in records:
            expected_ids.append(
                self.repo.add(
                    "journals",
                    {
                        "patient_id": patient_id,
                        "timestamp": timestamp,
                        "text": text,
                    },
                )
            )
        self.repo.add(
            "journals",
            {
                "patient_id": patient_id + 1,
                "timestamp": "2026-11-29T12:00",
                "text": "Another patient's entry",
            },
        )

        entries = self.patient_service.list_journals()

        self.assertEqual(
            [entry.id for entry in entries],
            [expected_ids[2], expected_ids[1], expected_ids[0]],
        )
        self.assertEqual(
            [entry.text for entry in entries],
            ["Latest", "Earlier", "Oldest"],
        )


class TestMyMHWP(PatientServiceTestCase):
    def test_returns_assigned_mhwp(self):
        mhwp = self.patient_service.my_mhwp()

        self.assertIsInstance(mhwp, MHWP)
        self.assertEqual(mhwp.username, "mhwp1")

    def test_returns_none_for_unassigned_patient(self):
        session = self.login("patient8")
        service = PatientService(self.repo, session)

        self.assertIsNone(service.my_mhwp())

    def test_returns_none_when_assignment_does_not_point_to_an_mhwp(self):
        patient_record = self.repo.get("users", self.session.user.id)
        patient_record["mhwp_id"] = self.session.user.id
        self.repo.update("users", patient_record)

        self.assertIsNone(self.patient_service.my_mhwp())

    def test_missing_patient_record_raises_not_found(self):
        self.repo.delete("users", self.session.user.id)

        with self.assertRaises(NotFound):
            self.patient_service.my_mhwp()

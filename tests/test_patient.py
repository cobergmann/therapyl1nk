"""P3: P-a profile, P-b mood, P-c journal (services/patient.py).
The clock is frozen at Wed 11 Nov 2026 08:00 (tests/base.py)."""

from app.services.patient import PatientService
from app.utils import dates
from app.utils.constants import Collection
from app.utils.errors import AlreadyExists, PermissionDenied, ValidationError
from tests.base import TODAY, ServiceTestCase, todo


class TestPatientService(ServiceTestCase):
    def setUp(self):
        super().setUp()
        self.session = self.login("patient1")
        self.patient = PatientService(self.repo, self.session)

    @todo("P3")
    def test_update_profile_changes_only_the_given_fields(self):
        updated = self.patient.update_profile(email="Alice.New@Example.com")
        self.assertEqual((updated.email, updated.first_name), ("alice.new@example.com", "Alice"))
        self.assertEqual(self.session.user.email, "alice.new@example.com")
        self.assertEqual(self.repo.get_user_by_username("patient1")["email"], "alice.new@example.com")

    @todo("P3")
    def test_update_profile_rejects_bad_values(self):
        with self.assertRaises(ValidationError):
            self.patient.update_profile(emergency_email="not-an-email")
        with self.assertRaises(ValidationError):
            self.patient.update_profile(first_name="R2D2")

    @todo("P3")
    def test_log_mood_for_today(self):
        self.assertIsNone(self.patient.mood_today())
        mood = self.patient.log_mood(3, "Slept badly")
        self.assertEqual((mood.date, mood.level, mood.comment), (dates.to_str(TODAY), 3, "Slept badly"))
        self.assertEqual(self.patient.mood_today().level, 3)

    @todo("P3")
    def test_a_second_mood_today_needs_overwrite(self):
        first = self.patient.log_mood(3)
        with self.assertRaises(AlreadyExists):
            self.patient.log_mood(2)
        second = self.patient.log_mood(2, overwrite=True)
        self.assertEqual((second.id, second.level), (first.id, 2))
        today = self.repo.find(Collection.MOODS, patient_id=self.session.user.id, date=dates.to_str(TODAY))
        self.assertEqual(len(today), 1)

    @todo("P3")
    def test_bad_levels_and_long_comments_are_refused(self):
        for bad in (0, 7):
            with self.subTest(level=bad), self.assertRaises(ValidationError):
                self.patient.log_mood(bad)
        with self.assertRaises(ValidationError):
            self.patient.log_mood(3, "x" * 501)

    @todo("P3")
    def test_list_moods(self):
        moods = self.patient.list_moods(days=7)
        self.assertTrue(moods)
        self.assertTrue(all(m.patient_id == self.session.user.id for m in moods))
        self.assertEqual([m.date for m in moods], sorted(m.date for m in moods))

    @todo("P3")
    def test_journal_is_stamped_and_listed_newest_first(self):
        entry = self.patient.add_journal("Walked by the river.\nFelt calmer.")
        self.assertEqual(entry.timestamp, dates.now_str())
        entries = self.patient.list_journals()
        self.assertEqual(entries[0].id, entry.id)
        stamps = [e.timestamp for e in entries]
        self.assertEqual(stamps, sorted(stamps, reverse=True))

    @todo("P3")
    def test_an_empty_journal_entry_is_refused(self):
        with self.assertRaises(ValidationError):
            self.patient.add_journal("   ")

    @todo("P3")
    def test_my_mhwp(self):
        self.assertEqual(self.patient.my_mhwp().username, "mhwp1")
        self.assertIsNone(PatientService(self.repo, self.login("patient8")).my_mhwp())

    @todo("P3")
    def test_a_disabled_patient_cannot_change_anything(self):
        self.set_disabled("patient1")
        disabled = PatientService(self.repo, self.login("patient1"))
        for call in (lambda: disabled.log_mood(4), lambda: disabled.add_journal("Hi"),
                     lambda: disabled.update_profile(first_name="Al")):
            with self.assertRaises(PermissionDenied):
                call()

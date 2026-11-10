"""P6: M-c notes and M-d conditions (services/mhwp.py).
The clock is frozen at Wed 11 Nov 2026 08:00 (tests/base.py)."""

from app.services.mhwp import MHWPService
from app.utils import dates
from app.utils.errors import PermissionDenied, ValidationError
from tests.base import ServiceTestCase, todo


class TestMHWPService(ServiceTestCase):
    def setUp(self):
        super().setUp()
        self.mhwp = MHWPService(self.repo, self.login("mhwp1"))
        self.alice = self.user_id("patient1")

    @todo("P6")
    def test_my_patients(self):
        self.assertEqual([p.username for p in self.mhwp.my_patients()], ["patient1", "patient2", "patient3"])

    @todo("P6")
    def test_set_conditions_from_the_list(self):
        patient = self.mhwp.set_conditions(self.alice, ["Anxiety", "Insomnia"])
        self.assertEqual(patient.conditions, ["Anxiety", "Insomnia"])
        self.assertEqual(self.repo.get_user_by_username("patient1")["conditions"], ["Anxiety", "Insomnia"])

    @todo("P6")
    def test_made_up_conditions_are_refused(self):
        with self.assertRaises(ValidationError):
            self.mhwp.set_conditions(self.alice, ["Sadness"])

    @todo("P6")
    def test_add_note_appends_with_date_and_author(self):
        before = len(self.repo.get_user_by_username("patient1")["notes"])
        note = self.mhwp.add_note(self.alice, "Discussed sleep routine.")
        self.assertEqual(note, {"date": dates.today_str(), "author": "Ben Jones",
                                "text": "Discussed sleep routine."})
        notes = self.repo.get_user_by_username("patient1")["notes"]
        self.assertEqual((len(notes), notes[-1]), (before + 1, note))

    @todo("P6")
    def test_an_empty_note_is_refused(self):
        with self.assertRaises(ValidationError):
            self.mhwp.add_note(self.alice, "   ")

    @todo("P6")
    def test_record_has_everything_for_the_screen(self):
        record = self.mhwp.record(self.alice)
        self.assertEqual(set(record), {"patient", "conditions", "notes", "recent_moods"})
        self.assertEqual(record["patient"].username, "patient1")
        self.assertTrue(record["recent_moods"])

    @todo("P6")
    def test_other_mhwps_patients_are_off_limits(self):
        dana = self.user_id("patient4")   # mhwp2's patient
        for call in (lambda: self.mhwp.record(dana), lambda: self.mhwp.add_note(dana, "Hi"),
                     lambda: self.mhwp.set_conditions(dana, ["Stress"])):
            with self.assertRaises(PermissionDenied):
                call()

    @todo("P6")
    def test_a_disabled_mhwp_cannot_write(self):
        self.set_disabled("mhwp1")
        with self.assertRaises(PermissionDenied):
            MHWPService(self.repo, self.login("mhwp1")).add_note(self.alice, "Note")

"""P1: the dataclasses and their conversion to and from dicts."""

import unittest

from app.models.appointment import Appointment, Status
from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.resource import Resource
from app.models.user import MHWP, Admin, Patient, User, user_from_dict
from app.utils.constants import Role
from app.utils.errors import DataFileError


class TestUsers(unittest.TestCase):
    def test_patient_round_trip(self):
        alice = Patient(username="patient1", first_name="Alice", last_name="Smith",
                        email="alice@example.com", emergency_email="mum@example.com", mhwp_id=2,
                        conditions=["Anxiety"],
                        notes=[{"date": "2026-11-02", "author": "Ben Jones", "text": "First session."}],
                        id=5)
        self.assertEqual(Patient.from_dict(alice.to_dict()), alice)
        self.assertEqual(alice.to_dict()["role"], Role.PATIENT)

    def test_user_from_dict_picks_the_class(self):
        for role, user_class in ((Role.ADMIN, Admin), (Role.MHWP, MHWP), (Role.PATIENT, Patient)):
            user = user_from_dict({"id": 1, "username": "x", "role": role})
            self.assertIsInstance(user, user_class)
            self.assertIsInstance(user, User)

    def test_unknown_keys_are_ignored_and_missing_ones_get_defaults(self):
        admin = user_from_dict({"id": 1, "username": "admin", "role": Role.ADMIN,
                                "emergency_email": "x@example.com", "mhwp_id": 3})
        self.assertFalse(hasattr(admin, "emergency_email"))
        patient = user_from_dict({"id": 2, "username": "patient1", "role": Role.PATIENT})
        self.assertEqual((patient.conditions, patient.notes, patient.mhwp_id), ([], [], None))

    def test_bad_records_are_data_errors(self):
        with self.assertRaises(DataFileError):
            user_from_dict({"id": 1, "role": Role.PATIENT})                 # no username
        with self.assertRaises(DataFileError):
            user_from_dict({"id": 1, "username": "x", "role": "superuser"})

    def test_full_name(self):
        self.assertEqual(MHWP(username="mhwp3", first_name="Tom", last_name="O'Neill").full_name,
                         "Tom O'Neill")

    def test_new_objects_have_no_id_until_saved(self):
        self.assertIsNone(Patient(username="new").id)

    def test_to_dict_is_a_copy(self):
        alice = Patient(username="patient1", conditions=["Anxiety"])
        alice.to_dict()["conditions"].append("Stress")
        self.assertEqual(alice.conditions, ["Anxiety"])

    def test_from_dict_does_not_share_lists_with_the_dict(self):
        data = {"username": "patient1", "role": Role.PATIENT, "conditions": ["Anxiety"]}
        Patient.from_dict(data).conditions.append("Stress")
        self.assertEqual(data["conditions"], ["Anxiety"])


class TestOtherRecords(unittest.TestCase):
    def test_appointment(self):
        appt = Appointment(patient_id=2, mhwp_id=5, start="2026-11-12T14:00:00", end="2026-11-12T15:00:00")
        self.assertEqual(appt.status, Status.REQUESTED)
        self.assertTrue(appt.is_active)
        self.assertEqual((appt.start_dt.hour, appt.end_dt.hour), (14, 15))
        self.assertEqual(Appointment.from_dict(appt.to_dict()), appt)

    def test_mood_labels(self):
        mood = MoodEntry(patient_id=2, date="2026-11-09", level=3)
        self.assertEqual((mood.name, mood.colour, mood.label), ("Low", "orange", "Low (orange)"))

    def test_journal_and_resource_round_trip(self):
        entry = JournalEntry(patient_id=2, timestamp="2026-11-09T21:14:00", text="One\nTwo", id=12)
        self.assertEqual(JournalEntry.from_dict(entry.to_dict()), entry)
        resource = Resource(title="Body Scan for Sleep", source="freemindfulness.org",
                            url="https://www.freemindfulness.org/download", minutes=12, kind="audio",
                            tags=["sleep"], id=1)
        self.assertEqual(Resource.from_dict(resource.to_dict()), resource)

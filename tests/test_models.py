"""P1: the model classes and their to_dict() / from_dict()."""

import unittest

from app.models.appointment import Appointment
from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.resource import Resource
from app.models.user import Admin, MHWP, Patient, user_from_dict
from app.utils.errors import DataFileError


class TestUsers(unittest.TestCase):
    def test_a_patient_is_the_same_after_to_dict_and_from_dict(self):
        alice = Patient(
            "patient1",
            "Alice",
            "Smith",
            "alice@example.com",
            "mum@example.com",
            mhwp_id=2,
            conditions=["Anxiety"],
            user_id=5,
        )
        loaded = Patient.from_dict(alice.to_dict())
        self.assertEqual(loaded.to_dict(), alice.to_dict())

    def test_user_from_dict_picks_the_right_class(self):
        users = [
            Admin("admin", "Sam", "Taylor", "admin@example.com"),
            MHWP("mhwp1", "Ben", "Jones", "ben@example.com", "Counselling"),
            Patient("patient1", "Alice", "Smith", "alice@example.com"),
        ]
        for user in users:
            loaded = user_from_dict(user.to_dict())
            self.assertEqual(type(loaded), type(user))
            self.assertEqual(loaded.to_dict(), user.to_dict())

    def test_an_unknown_role_is_a_data_error(self):
        data = Admin("admin", "Sam", "Taylor", "admin@example.com").to_dict()
        data["role"] = "superuser"
        self.assertRaises(DataFileError, user_from_dict, data)

    def test_full_name_and_role(self):
        tom = MHWP("mhwp3", "Tom", "O'Neill", "tom@example.com")
        self.assertEqual(tom.full_name(), "Tom O'Neill")
        self.assertEqual(tom.role, "mhwp")
        for cls in (Admin, MHWP, Patient):
            with self.subTest(role=cls.ROLE):
                user = cls("user", "First", "Last", "user@example.com")
                self.assertEqual(user.role, cls.ROLE)

    def test_every_patient_gets_their_own_lists(self):
        alice = Patient("patient1", "Alice", "Smith", "alice@example.com")
        omar = Patient("patient2", "Omar", "Haddad", "omar@example.com")
        alice.conditions.append("Stress")
        self.assertEqual(omar.conditions, [])


class TestOtherRecords(unittest.TestCase):
    def test_appointment_requested(self):
        appointment = Appointment(
            5,
            2,
            "2026-11-12T14:00",
            "2026-11-12T15:00",
            requested_at="2026-11-10T14:00",
        )
        self.assertEqual(appointment.status, Appointment.REQUESTED)
        loaded = Appointment.from_dict(appointment.to_dict())
        self.assertEqual(loaded.to_dict(), appointment.to_dict())

    def test_appointment_cancelled(self):
        appointment = Appointment(
            5,
            2,
            "2026-11-12T14:00",
            "2026-11-12T15:00",
            status=Appointment.CANCELLED,
            requested_at="2026-11-10T14:00",
            confirmed_at="2026-11-10T15:00",
            cancelled_at="2026-11-11T14:00",
            cancelled_by=2,
            reason="Out sick",
        )
        self.assertEqual(appointment.status, Appointment.CANCELLED)
        loaded = Appointment.from_dict(appointment.to_dict())
        self.assertEqual(loaded.to_dict(), appointment.to_dict())

    def test_appointment_timestamps_are_saved_and_loaded(self):
        # The round-trip tests above compare to_dict() with to_dict(), so they pass
        # even when to_dict() drops a field. These assert the keys are really there.
        appointment = Appointment(
            5,
            2,
            "2026-11-12T14:00",
            "2026-11-12T15:00",
            status=Appointment.CANCELLED,
            requested_at="2026-11-10T14:00",
            confirmed_at="2026-11-10T15:00",
            cancelled_at="2026-11-11T14:00",
        )
        saved = appointment.to_dict()
        self.assertEqual(saved["requested_at"], "2026-11-10T14:00")
        self.assertEqual(saved["confirmed_at"], "2026-11-10T15:00")
        self.assertEqual(saved["cancelled_at"], "2026-11-11T14:00")
        self.assertEqual(Appointment.from_dict(saved).requested_at, "2026-11-10T14:00")

    def test_mood_and_journal(self):
        mood = MoodEntry(5, "2026-11-09", 3, "Slept badly")
        self.assertEqual(MoodEntry.from_dict(mood.to_dict()).to_dict(), mood.to_dict())
        entry = JournalEntry(5, "2026-11-09T21:14", "Walked by the river.")
        self.assertEqual(
            JournalEntry.from_dict(entry.to_dict()).to_dict(), entry.to_dict()
        )

    def test_resource_loads_from_catalogue_dictionary(self):
        data = {
            "id": 1,
            "title": "Body Scan for Sleep",
            "source": "freemindfulness.org",
            "url": "https://www.freemindfulness.org/download",
            "minutes": 12,
            "kind": "audio",
            "tags": ["sleep"],
            "description": "A guided body scan.",
        }
        resource = Resource.from_dict(data)
        self.assertEqual(resource.id, 1)
        self.assertEqual(resource.title, "Body Scan for Sleep")
        self.assertEqual(resource.url, "https://www.freemindfulness.org/download")
        self.assertEqual(resource.tags, ["sleep"])
        self.assertEqual(resource.minutes, 12)

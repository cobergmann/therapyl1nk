import tempfile
import unittest

from app.storage.repository import Repository
from app.storage.seed import create_demo_data
from app.models.appointment import Appointment

from datetime import datetime, date, timedelta
from app.services.auth import AuthService
from app.services.booking import BookingService
from app.utils.errors import (
    ValidationError,
    AlreadyExists,
    PermissionDenied,
    InvalidState,
    NotFound,
)

class TestBooking(unittest.TestCase):

    def setUp(self):

        today = date.today()
        days_until_monday = 7 - today.weekday()
        next_monday = today + timedelta(days=days_until_monday)
        self.monday = datetime(
            next_monday.year,
            next_monday.month,
            next_monday.day,
            10
        )
        
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.repo = Repository(self.temp_dir.name)
        create_demo_data(self.repo)

        appointment = Appointment(
            patient_id=5,
            mhwp_id=2,
            start=(self.monday - timedelta(days=7)).isoformat(),
            end=(self.monday - timedelta(days=7) + timedelta(hours=1)).isoformat(),
            status="REQUESTED"
        )
        self.repo.add("appointments", appointment.to_dict())

    def test_request_rejects_weekends(self):
        session = AuthService(self.repo).login("patient1", "")
        booking = BookingService(self.repo, session)

        saturday = self.monday + timedelta(days=5)

        with self.assertRaises(ValidationError):
            booking.request(session.user.mhwp_id, saturday)

    def test_request_valid_appointment(self):
        session = AuthService(self.repo).login("patient1", "")
        booking = BookingService(self.repo, session)

        monday = self.monday

        appointment = booking.request(
            session.user.mhwp_id,
            monday
        )
        
        self.assertEqual(appointment.status, "REQUESTED")
        self.assertEqual(appointment.start, monday.isoformat())

    def test_request_rejects_overlapping_appointment(self):
        session = AuthService(self.repo).login("patient1", "")
        booking = BookingService(self.repo, session)

        monday = self.monday

        booking.request(session.user.mhwp_id, monday)

        with self.assertRaises(AlreadyExists):
            booking.request(session.user.mhwp_id, monday)

    def test_disabled_patient_cannot_book(self):
        session = AuthService(self.repo).login("patient1", "")
        session.user.is_disabled = True

        booking = BookingService(self.repo, session)

        monday = self.monday

        with self.assertRaises(PermissionDenied):
            booking.request(session.user.mhwp_id, monday)

    def test_patient_can_cancel_appointment(self):
        session = AuthService(self.repo).login("patient1", "")
        booking = BookingService(self.repo, session)

        monday = self.monday

        appointment = booking.request(session.user.mhwp_id, monday)

        cancelled = booking.cancel(appointment.id)

        self.assertEqual(cancelled.status, "CANCELLED")

    def test_mhwp_can_confirm_appointment(self):
        patient_session = AuthService(self.repo).login("patient1", "")
        patient_booking = BookingService(self.repo, patient_session)

        monday = self.monday
        appointment = patient_booking.request(
            patient_session.user.mhwp_id, monday
        )

        mhwp_session = AuthService(self.repo).login("mhwp1", "")
        mhwp_booking = BookingService(self.repo, mhwp_session)

        confirmed = mhwp_booking.confirm(appointment.id)
        self.assertEqual(confirmed.status, "CONFIRMED")

    def test_wrong_mhwp_cannot_confirm(self):
        patient_session = AuthService(self.repo).login("patient1", "")
        patient_booking = BookingService(self.repo, patient_session)

        monday = self.monday
        appointment = patient_booking.request(
            patient_session.user.mhwp_id, monday
        )

        wrong_session = AuthService(self.repo).login("mhwp2", "")
        wrong_booking = BookingService(self.repo, wrong_session)

        with self.assertRaises(PermissionDenied):
            wrong_booking.confirm(appointment.id)

    def test_invalid_appointment_states(self):
        patient_session = AuthService(self.repo).login("patient1", "")
        patient_booking = BookingService(self.repo, patient_session)

        monday = self.monday
        appointment = patient_booking.request(
            patient_session.user.mhwp_id, monday
        )

        mhwp_session = AuthService(self.repo).login("mhwp1", "")
        mhwp_booking = BookingService(self.repo, mhwp_session)

        mhwp_booking.confirm(appointment.id)

        with self.assertRaises(InvalidState):
            mhwp_booking.confirm(appointment.id)

        patient_booking.cancel(appointment.id)

        with self.assertRaises(InvalidState):
            patient_booking.cancel(appointment.id)

    def test_reschedule_appointment(self):
        session = AuthService(self.repo).login("patient1", "")
        booking = BookingService(self.repo, session)

        original = self.monday
        new_time = self.monday + timedelta(days=1, hours=1)

        appointment = booking.request(session.user.mhwp_id, original)
        rescheduled = booking.reschedule(appointment.id, new_time)

        self.assertEqual(rescheduled.status, "REQUESTED")
        self.assertEqual(rescheduled.start, new_time.isoformat())

        old_data = self.repo.get("appointments", appointment.id)
        self.assertEqual(old_data["status"], "CANCELLED")

    def test_invalid_appointment_hours(self):
        session = AuthService(self.repo).login("patient1", "")
        booking = BookingService(self.repo, session)

        invalid_times = [
            self.monday.replace(hour=8),
            self.monday.replace(hour=17),
            self.monday.replace(minute=30),
            self.monday.replace(second=30),
        ]

        for start in invalid_times:
            with self.subTest(start=start):
                with self.assertRaises(ValidationError):
                    booking.request(session.user.mhwp_id, start)

    def test_booking_changes_are_saved(self):
        session = AuthService(self.repo).login("patient1", "")
        booking = BookingService(self.repo, session)

        monday = self.monday
        appointment = booking.request(session.user.mhwp_id, monday)

        saved = self.repo.get("appointments", appointment.id)
        self.assertEqual(saved["status"], "REQUESTED")

        booking.cancel(appointment.id)

        saved_after = self.repo.get("appointments", appointment.id)
        self.assertEqual(saved_after["status"], "CANCELLED")

    def test_calendar_and_upcoming(self):
        session = AuthService(self.repo).login("patient1", "")
        booking = BookingService(self.repo, session)

        monday = self.monday
        appointment = booking.request(session.user.mhwp_id, monday)

        slots = booking.week_slots(
            session.user.mhwp_id, monday.date()
        )

        self.assertEqual(len(slots), 40)

        matching = [slot for slot in slots if slot.start == monday]
        self.assertEqual(len(matching), 1)
        self.assertEqual(matching[0].status, "requested")

        upcoming = booking.upcoming(within_hours=24 * 365)
        self.assertTrue(
            any(item.id == appointment.id for item in upcoming)
        )


    def test_nonexistent_appointment(self):
        patient = AuthService(self.repo).login("patient1", "")
        booking = BookingService(self.repo, patient)

        with self.assertRaises(NotFound):
            booking.cancel(999999)

        mhwp = AuthService(self.repo).login("mhwp1", "")
        mhwp_booking = BookingService(self.repo, mhwp)

        with self.assertRaises(NotFound):
            mhwp_booking.confirm(999999)

    def test_wrong_roles_cannot_book_or_confirm(self):
        patient = AuthService(self.repo).login("patient1", "")
        patient_booking = BookingService(self.repo, patient)

        with self.assertRaises(PermissionDenied):
            patient_booking.confirm(1)

        mhwp = AuthService(self.repo).login("mhwp1", "")
        mhwp_booking = BookingService(self.repo, mhwp)

        with self.assertRaises(PermissionDenied):
            mhwp_booking.request(2, self.monday)

    def test_cancelled_slot_can_be_rebooked(self):
        session = AuthService(self.repo).login("patient1", "")
        booking = BookingService(self.repo, session)

        start = self.monday

        first = booking.request(session.user.mhwp_id, start)
        booking.cancel(first.id)

        second = booking.request(session.user.mhwp_id, start)

        self.assertEqual(second.status, "REQUESTED")
        self.assertNotEqual(first.id, second.id)

    def test_appointment_lists(self):
        patient = AuthService(self.repo).login("patient1", "")
        booking = BookingService(self.repo, patient)

        appointment = booking.request(
            patient.user.mhwp_id,
            self.monday
        )

        patient_list = booking.for_patient(patient.user.id)
        self.assertTrue(any(a.id == appointment.id for a in patient_list))

        mhwp = AuthService(self.repo).login("mhwp1", "")
        mhwp_booking = BookingService(self.repo, mhwp)

        mhwp_list = mhwp_booking.for_mhwp(mhwp.user.id)
        self.assertTrue(any(a.id == appointment.id for a in mhwp_list))

        pending = mhwp_booking.pending_for_mhwp(mhwp.user.id)
        self.assertTrue(any(a.id == appointment.id for a in pending))

        mhwp_booking.confirm(appointment.id)

        pending_after = mhwp_booking.pending_for_mhwp(mhwp.user.id)
        self.assertFalse(any(a.id == appointment.id for a in pending_after))

    def test_reschedule_conflict_preserves_original(self):
        session = AuthService(self.repo).login("patient1", "")
        booking = BookingService(self.repo, session)

        original_start = self.monday
        occupied_start = self.monday + timedelta(days=1, hours=1)

        original = booking.request(session.user.mhwp_id, original_start)
        booking.request(session.user.mhwp_id, occupied_start)

        with self.assertRaises(AlreadyExists):
            booking.reschedule(original.id, occupied_start)

        saved = self.repo.get("appointments", original.id)

        self.assertEqual(saved["status"], "REQUESTED")
        self.assertEqual(saved["start"], original_start.isoformat())

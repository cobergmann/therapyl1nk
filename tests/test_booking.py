"""P4: P-e, M-a, M-b (services/booking.py).

The clock is frozen at Wed 11 Nov 2026 08:00. Seed data for mhwp1 that week:
Mon 09 09:00 confirmed (patient1), Thu 12 10:00 confirmed (patient1),
Fri 13 14:00 requested (patient3), Mon 16 11:00 requested (patient2).
"""

from datetime import date, datetime

from app.services.booking import BookingService, Slot
from app.utils.constants import Collection, Event, SlotStatus, Status
from app.utils.errors import AlreadyExists, InvalidState, PermissionDenied, ValidationError
from tests.base import ServiceTestCase, todo

MONDAY = date(2026, 11, 9)
FREE_SLOT = datetime(2026, 11, 12, 13, 0)   # Thu 13:00 - free for mhwp1


class FakeEmail:
    """Stands in for EmailService and records what BookingService asked it to send."""

    def __init__(self):
        self.sent = []

    def notify_appointment(self, appt, event):
        self.sent.append((appt.id, event))
        return ["outbox", "outbox"]


class BookingTestCase(ServiceTestCase):
    def setUp(self):
        super().setUp()
        self.email = FakeEmail()
        self.mhwp1 = self.user_id("mhwp1")

    def booking_for(self, username: str) -> BookingService:
        return BookingService(self.repo, self.login(username), self.email)

    def first_request_id(self) -> int:
        """mhwp1's Fri 13 Nov 14:00 request from patient3."""
        return self.repo.find_one(Collection.APPOINTMENTS, mhwp_id=self.mhwp1,
                                  status=Status.REQUESTED)["id"]


class TestCalendarData(BookingTestCase):
    @todo("P4")
    def test_a_week_has_40_slots_in_time_order(self):
        slots = self.booking_for("patient1").week_slots(self.mhwp1, MONDAY)
        self.assertEqual(len(slots), 40)
        self.assertIsInstance(slots[0], Slot)
        self.assertEqual((slots[0].start, slots[-1].start),
                         (datetime(2026, 11, 9, 9), datetime(2026, 11, 13, 16)))
        self.assertEqual([s.start for s in slots], sorted(s.start for s in slots))

    @todo("P4")
    def test_slot_statuses(self):
        slots = {s.start: s for s in self.booking_for("patient1").week_slots(self.mhwp1, MONDAY)}
        self.assertEqual(slots[datetime(2026, 11, 10, 9)].status, SlotStatus.PAST)
        mine = slots[datetime(2026, 11, 12, 10)]
        self.assertEqual((mine.status, mine.mine), (SlotStatus.CONFIRMED, True))
        theirs = slots[datetime(2026, 11, 13, 14)]
        self.assertEqual((theirs.status, theirs.mine), (SlotStatus.REQUESTED, False))
        self.assertEqual(slots[FREE_SLOT].status, SlotStatus.FREE)


class TestRequest(BookingTestCase):
    @todo("P4")
    def test_request_a_free_slot(self):
        appt = self.booking_for("patient1").request(self.mhwp1, FREE_SLOT)
        self.assertEqual(appt.status, Status.REQUESTED)
        self.assertEqual((appt.start, appt.end), ("2026-11-12T13:00:00", "2026-11-12T14:00:00"))
        self.assertIsNotNone(appt.id)

    @todo("P4")
    def test_impossible_slots_are_refused(self):
        booking = self.booking_for("patient1")
        for start in (datetime(2026, 11, 10, 13),       # in the past
                      datetime(2026, 11, 12, 8),        # before opening
                      datetime(2026, 11, 12, 17),       # after the last slot
                      datetime(2026, 11, 12, 13, 30),   # not on the hour
                      datetime(2026, 11, 14, 10)):      # Saturday
            with self.subTest(start=start), self.assertRaises(ValidationError):
                booking.request(self.mhwp1, start)

    @todo("P4")
    def test_only_with_your_own_mhwp(self):
        with self.assertRaises(PermissionDenied):
            self.booking_for("patient1").request(self.user_id("mhwp2"), FREE_SLOT)

    @todo("P4")
    def test_a_taken_slot_is_refused(self):
        with self.assertRaises(AlreadyExists):
            self.booking_for("patient2").request(self.mhwp1, datetime(2026, 11, 12, 10))

    @todo("P4")
    def test_a_disabled_patient_cannot_book(self):
        self.set_disabled("patient1")
        with self.assertRaises(PermissionDenied):
            self.booking_for("patient1").request(self.mhwp1, FREE_SLOT)


class TestConfirmAndCancel(BookingTestCase):
    @todo("P4")
    def test_the_mhwp_confirms_and_both_are_emailed(self):
        appt = self.booking_for("mhwp1").confirm(self.first_request_id())
        self.assertEqual(appt.status, Status.CONFIRMED)
        self.assertEqual(self.email.sent, [(appt.id, Event.CONFIRMED)])

    @todo("P4")
    def test_only_requested_appointments_can_be_confirmed(self):
        booking = self.booking_for("mhwp1")
        appt_id = self.first_request_id()
        booking.confirm(appt_id)
        with self.assertRaises(InvalidState):
            booking.confirm(appt_id)

    @todo("P4")
    def test_the_patient_cancels_once(self):
        patient3 = self.booking_for("patient3")
        appt = patient3.cancel(self.first_request_id(), reason="Clash with work")
        self.assertEqual((appt.status, appt.cancelled_by, appt.reason),
                         (Status.CANCELLED, self.user_id("patient3"), "Clash with work"))
        self.assertEqual(self.email.sent, [(appt.id, Event.CANCELLED)])
        with self.assertRaises(InvalidState):
            patient3.cancel(appt.id)

    @todo("P4")
    def test_strangers_cannot_cancel(self):
        for username in ("patient1", "mhwp2"):
            with self.subTest(username=username), self.assertRaises(PermissionDenied):
                self.booking_for(username).cancel(self.first_request_id())

    @todo("P4")
    def test_disabled_users_cannot_cancel(self):
        self.set_disabled("patient3")
        with self.assertRaises(PermissionDenied):
            self.booking_for("patient3").cancel(self.first_request_id())

    @todo("P4")
    def test_lists(self):
        booking = self.booking_for("mhwp1")
        self.assertEqual([a.start for a in booking.pending_for_mhwp(self.mhwp1)],
                         ["2026-11-13T14:00:00", "2026-11-16T11:00:00"])
        self.assertEqual(len(booking.for_mhwp(self.mhwp1)), 6)
        self.assertEqual(len(booking.for_mhwp(self.mhwp1, statuses=[Status.CONFIRMED])), 3)
        starts = [a.start for a in booking.for_patient(self.user_id("patient1"))]
        self.assertEqual(starts, sorted(starts))

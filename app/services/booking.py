"""Appointments: P-e (book / cancel), M-a (calendar data), M-b (confirm / cancel) (P4).

Appointment states: REQUESTED -> CONFIRMED -> CANCELLED, or REQUESTED -> CANCELLED.
The service that changes an appointment's state sends the emails: confirm() and
cancel() call self.email.notify_appointment(appt, event) themselves, so a menu
never sends email.
"""

from dataclasses import dataclass
from datetime import date, datetime
from typing import List, Optional, Sequence

from app.models.appointment import Appointment
from app.services.base import BaseService


@dataclass
class Slot:
    """One hour on an MHWP's calendar (booking -> calendar view). Never stored."""
    start: datetime
    status: str                          # SlotStatus.FREE / REQUESTED / CONFIRMED / PAST
    appointment_id: Optional[int] = None
    mine: bool = False                   # the appointment belongs to the logged-in user


class BookingService(BaseService):
    def __init__(self, repo, session, email):
        super().__init__(repo, session)
        self.email = email   # an EmailService (tests pass a fake with notify_appointment)

    def week_slots(self, mhwp_id: int, week_start: date) -> List[Slot]:
        """Every working-hour slot of that week in time order: Monday-Friday, slots
        starting 9:00-16:00, so 40 slots. Status is PAST before dates.now();
        otherwise REQUESTED or CONFIRMED if an active appointment of this MHWP
        starts then, else FREE. mine is True when that appointment is the
        logged-in patient's own (for an MHWP: any of their appointments)."""
        raise NotImplementedError("P4: BookingService.week_slots (M-a)")

    def request(self, mhwp_id: int, start: datetime) -> Appointment:
        """P-e: the logged-in patient asks for a slot. Checks, in this order:
        it is the patient's own MHWP (PermissionDenied); in the future, on a
        working day, within working hours and on the hour (ValidationError);
        no clash (AlreadyExists). Saves a REQUESTED appointment whose end is
        start + 60 minutes and returns it."""
        raise NotImplementedError("P4: BookingService.request (P-e)")

    def confirm(self, appointment_id: int) -> Appointment:
        """M-b: the MHWP confirms one of their own REQUESTED appointments
        (InvalidState for any other status), then calls
        self.email.notify_appointment(appt, Event.CONFIRMED)."""
        raise NotImplementedError("P4: BookingService.confirm (M-b)")

    def cancel(self, appointment_id: int, reason: str = "") -> Appointment:
        """P-e / M-b: the appointment's patient or MHWP cancels it (PermissionDenied
        for anyone else). Opens with self._require_active(). Cancelling a cancelled
        appointment raises InvalidState. Stores cancelled_by and the reason, then
        calls self.email.notify_appointment(appt, Event.CANCELLED)."""
        raise NotImplementedError("P4: BookingService.cancel (P-e / M-b)")

    def for_patient(self, patient_id: int) -> List[Appointment]:
        """The patient's appointments, by start time."""
        raise NotImplementedError("P4: BookingService.for_patient")

    def for_mhwp(self, mhwp_id: int, statuses: Optional[Sequence[str]] = None) -> List[Appointment]:
        """The MHWP's appointments (only these statuses, if given), by start time."""
        raise NotImplementedError("P4: BookingService.for_mhwp")

    def pending_for_mhwp(self, mhwp_id: int) -> List[Appointment]:
        """The MHWP's REQUESTED appointments that are still in the future, by start time."""
        raise NotImplementedError("P4: BookingService.pending_for_mhwp")

    def _check_conflict(self, mhwp_id: int, start: datetime) -> None:
        """Raise AlreadyExists("That slot is already taken. Pick a free one.") if an
        active (not cancelled) appointment of this MHWP starts at `start`."""
        raise NotImplementedError("P4: BookingService._check_conflict")

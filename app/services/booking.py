from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, date, time, timedelta
from pathlib import Path
from typing import Optional

from app.cli.prompts import warn
from app.models.appointment import Appointment
from app.models.user import MHWP, Patient, user_from_dict
from app.services.base import BaseService
from app.services.email import EmailService
from app.utils.errors import (
    AppError,
    ValidationError,
    PermissionDenied,
    NotFound,
    AlreadyExists,
    InvalidState,
)

from app.utils.dates import datetime_to_str, datetime_from_str, human, now_str


@dataclass
class Slot:
    start: datetime
    status: str  # "free" | "requested" | "confirmed" | "past"
    appointment_id: Optional[int] = None
    mine: bool = False  # the current user's own appointment


class BookingService(BaseService):
    def __init__(
        self, repo, session, email_service: EmailService | None = None
    ) -> None:
        super().__init__(repo, session)
        project_dir = Path(repo.data_folder).resolve().parent
        self.email_service = email_service or EmailService(
            repo, project_dir / "config.json", project_dir / "outbox"
        )
        self.last_notification_statuses: list[str] = []

    def week_slots(self, mhwp_id: int, week_start: date) -> list[Slot]:
        """Return all working-hour slots for the selected week, with their statuses."""

        slots = []
        current_datetime = datetime.now()
        appointments = self.repo.find("appointments", mhwp_id=mhwp_id)

        monday = week_start - timedelta(days=week_start.weekday())

        for i in range(5):
            slot_date = monday + timedelta(days=i)
            for y in range(9, 17):
                slot_start = datetime.combine(slot_date, time(hour=y))

                if slot_start <= current_datetime:
                    status = "past"
                else:
                    status = "free"

                appointment_id = None
                mine = False

                for appointment in appointments:
                    appointment_start = datetime_from_str(appointment["start"])
                    if appointment_start == slot_start and status != "past":
                        if appointment["status"] == "REQUESTED":
                            status = "requested"
                            appointment_id = appointment["id"]
                        elif appointment["status"] == "CONFIRMED":
                            status = "confirmed"
                            appointment_id = appointment["id"]
                        if appointment_id is not None:
                            if self.user is not None and self.user.role == "patient":
                                mine = appointment["patient_id"] == self.user.id

                slot = Slot(
                    start=slot_start,
                    status=status,
                    appointment_id=appointment_id,
                    mine=mine,
                )
                slots.append(slot)
        return slots

    def request(self, mhwp_id: int, start: datetime) -> Appointment:
        """P-e. Checks: it is the patient's own MHWP, in the future, within working hours, on the hour, no clash."""

        self._require_active()

        if self.user is None or self.user.role != "patient":
            raise PermissionDenied("Only patients can request appointments.")

        patient_data = self.repo.get("users", self.user.id)
        if patient_data is None:
            raise NotFound("Patient record not found.")
        if patient_data["mhwp_id"] != mhwp_id:
            raise PermissionDenied(
                "You can only request appointments with your own MHWP."
            )

        if start <= datetime.now():
            raise ValidationError("You can only request appointments in the future")

        if (
            start.hour < 9
            or start.hour > 16
            or start.minute != 0
            or start.second != 0
            or start.microsecond != 0
        ):
            raise ValidationError(
                "Appointments must start on the hour, between 9 AM and 5 PM."
            )

        if start.weekday() >= 5:
            raise ValidationError("Appointments can only be booked Monday to Friday.")
        self._check_conflict(mhwp_id, start)

        appointment = Appointment(
            patient_id=self.user.id,
            mhwp_id=mhwp_id,
            start=datetime_to_str(start),
            end=datetime_to_str(start + timedelta(hours=1)),
            status="REQUESTED",
            requested_at=now_str(),
        )

        new_id = self.repo.add("appointments", appointment.to_dict(), actor=self.user)

        appointment.id = new_id
        return appointment

    def join_waiting_list(self) -> None:
        """Join the waiting list for the patient's currently assigned MHWP."""
        self._require_role("patient")
        self._require_active()
        patient = self.repo.get("users", self.user.id)
        if patient is None:
            raise NotFound("Patient record not found.")
        mhwp_id = patient.get("mhwp_id")
        if mhwp_id is None:
            raise InvalidState("You need an assigned MHWP to join the waiting list.")
        mhwp = self.repo.get("users", mhwp_id)
        if mhwp is None or mhwp.get("is_disabled"):
            raise InvalidState("Your assigned MHWP is unavailable.")

        entries = self.repo.find("waiting_list", patient_id=self.user.id)
        if entries:
            if entries[0]["mhwp_id"] == mhwp_id:
                raise AlreadyExists("You are already on the waiting list.")
            self.repo.delete("waiting_list", entries[0]["id"], actor=self.user)
        self.repo.add(
            "waiting_list", {"patient_id": self.user.id, "mhwp_id": mhwp_id}, actor=self.user
        )

    def leave_waiting_list(self) -> None:
        """Remove the patient's waiting list entry."""
        self._require_role("patient")
        self._require_active()
        entries = self.repo.find("waiting_list", patient_id=self.user.id)
        if not entries:
            raise NotFound("You are not on the waiting list.")
        self.repo.delete("waiting_list", entries[0]["id"], actor=self.user)

    def cancel(self, appointment_id: int, reason: str = "") -> Appointment:

        self._require_active()

        appointment_data = self.repo.get("appointments", appointment_id)

        if appointment_data is None:
            raise NotFound("Appointment not found.")

        if self.user is None or self.user.role not in ["patient", "mhwp"]:
            raise PermissionDenied("Only patients or MHWPs can cancel appointments.")

        if (
            appointment_data["mhwp_id"] != self.user.id
            and appointment_data["patient_id"] != self.user.id
        ):
            raise PermissionDenied("You can only cancel appointments belonging to you.")

        if appointment_data["status"] == "CANCELLED":
            raise InvalidState("This appointment has already been cancelled.")

        if datetime_from_str(appointment_data["start"]) <= datetime.now():
            raise InvalidState("Cannot cancel a past appointment.")

        appointment_data["status"] = "CANCELLED"
        appointment_data["cancelled_at"] = now_str()
        appointment_data["cancelled_by"] = self.user.id
        appointment_data["reason"] = reason

        self.repo.update("appointments", appointment_data, actor=self.user)

        appointment = Appointment.from_dict(appointment_data)
        self._notify(appointment, "cancelled")
        self._notify_waiting_list(appointment)
        return appointment

    def _notify_waiting_list(self, appointment: Appointment) -> None:
        """Report offer failures after the appointment change has been saved."""
        try:
            self._offer_waiting_list_slot(appointment)
        except (AppError, ValueError) as error:
            warn(f"Could not offer the freed slot for appointment #{appointment.id}. {error}")

    def _offer_waiting_list_slot(self, appointment: Appointment) -> None:
        """Email the first eligible patient about a newly available future slot."""
        entries = self.repo.find("waiting_list", mhwp_id=appointment.mhwp_id)
        if not entries:
            return
        start = datetime_from_str(appointment.start)
        if start <= datetime.now():
            return
        mhwp = self.repo.get("users", appointment.mhwp_id)
        if mhwp is None or mhwp.get("is_disabled"):
            return

        for entry in entries:
            patient_id = entry["patient_id"]
            if patient_id == appointment.patient_id:
                continue
            patient = self.repo.get("users", patient_id)
            if (
                patient is None
                or patient.get("is_disabled")
                or patient.get("mhwp_id") != appointment.mhwp_id
            ):
                continue
            bookings = self.repo.find("appointments", patient_id=patient_id, start=appointment.start)
            if any(booking["status"] != Appointment.CANCELLED for booking in bookings):
                continue

            status = self.email_service.send(
                patient["email"],
                "TherapyLink appointment slot available",
                f"An appointment with your MHWP is available on {human(start)}.\n"
                "If the time works for you, sign in to TherapyLink to request it.",
                actor=self.user,
            )
            self.last_notification_statuses.append(status)
            self.repo.delete("waiting_list", entry["id"], actor=self.user)
            return

    def confirm(self, appointment_id: int) -> Appointment:
        """M-b. Only REQUESTED can be confirmed. On success: notify_appointment(appt, "confirmed")."""

        self._require_active()

        appointment_data = self.repo.get("appointments", appointment_id)

        if appointment_data is None:
            raise NotFound("Appointment not found.")

        if self.user is None or self.user.role != "mhwp":
            raise PermissionDenied(
                "Only mental health workers can confirm appointments"
            )

        if appointment_data["mhwp_id"] != self.user.id:
            raise PermissionDenied(
                "You can only confirm appointments for your own patients."
            )

        if appointment_data["status"] != "REQUESTED":
            raise InvalidState("Only requested appointments can be confirmed.")

        if datetime_from_str(appointment_data["start"]) <= datetime.now():
            raise InvalidState("Cannot confirm a past appointment.")

        appointment_data["status"] = "CONFIRMED"
        appointment_data["confirmed_at"] = now_str()
        self.repo.update("appointments", appointment_data, actor=self.user)

        appointment = Appointment.from_dict(appointment_data)
        self._notify(appointment, "confirmed")
        return appointment

    def for_patient(self, patient_id: int) -> list[Appointment]:
        if self.user is None or (
            self.user.role != "patient" or self.user.id != patient_id
        ):
            raise PermissionDenied("You can only view your own appointments.")

        data = self.repo.find("appointments", patient_id=patient_id)
        return [Appointment.from_dict(item) for item in data]

    def for_mhwp(
        self, mhwp_id: int, statuses: Optional[list[str]] = None
    ) -> list[Appointment]:

        if self.user is None or (self.user.role != "mhwp" or self.user.id != mhwp_id):
            raise PermissionDenied("You can only view your own appointments.")

        data = self.repo.find("appointments", mhwp_id=mhwp_id)

        if statuses is not None:
            data = [item for item in data if item["status"] in statuses]

        return [Appointment.from_dict(item) for item in data]

    def pending_for_mhwp(self, mhwp_id: int) -> list[Appointment]:
        return self.for_mhwp(mhwp_id, statuses=["REQUESTED"])

    def reschedule(self, appointment_id: int, new_start: datetime) -> Appointment:
        """Cancel the old one + create a new REQUESTED one; one email with both times."""
        self._require_active()

        appointment_data = self.repo.get("appointments", appointment_id)

        if appointment_data is None:
            raise NotFound("Appointment not found.")

        if self.user is None or self.user.role not in ["patient", "mhwp"]:
            raise PermissionDenied(
                "Only patients or MHWPs can reschedule appointments."
            )

        if (
            self.user.id != appointment_data["patient_id"]
            and self.user.id != appointment_data["mhwp_id"]
        ):
            raise PermissionDenied(
                "You can only reschedule appointments belonging to you."
            )

        if appointment_data["status"] == "CANCELLED":
            raise InvalidState("Cannot reschedule a cancelled appointment.")

        if datetime_from_str(appointment_data["start"]) <= datetime.now():
            raise InvalidState("Cannot reschedule a past appointment.")

        if new_start <= datetime.now():
            raise ValidationError("You can only reschedule to a future time.")

        if (
            new_start.hour < 9
            or new_start.hour > 16
            or new_start.minute != 0
            or new_start.second != 0
            or new_start.microsecond != 0
        ):

            raise ValidationError(
                "Appointments must start on the hour, between 9 AM and 5 PM."
            )

        if new_start.weekday() >= 5:
            raise ValidationError("Appointments can only be booked Monday to Friday.")

        self._check_conflict(appointment_data["mhwp_id"], new_start)

        appointment = Appointment(
            patient_id=appointment_data["patient_id"],
            mhwp_id=appointment_data["mhwp_id"],
            start=datetime_to_str(new_start),
            end=datetime_to_str(new_start + timedelta(hours=1)),
            status="REQUESTED",
            requested_at=now_str(),
        )

        new_id = self.repo.add("appointments", appointment.to_dict(), actor=self.user)

        appointment.id = new_id

        previous_start = appointment_data["start"]
        appointment_data["status"] = "CANCELLED"
        appointment_data["cancelled_at"] = now_str()
        appointment_data["cancelled_by"] = self.user.id
        appointment_data["reason"] = "Rescheduled"

        self.repo.update("appointments", appointment_data, actor=self.user)

        self._notify(appointment, "rescheduled", previous_start=previous_start)
        self._notify_waiting_list(Appointment.from_dict(appointment_data))

        return appointment

    def upcoming(self, within_hours: int = 24) -> list[Appointment]:
        if within_hours <= 0:
            raise ValidationError("within_hours must be greater than zero.")

        now = datetime.now()
        end = now + timedelta(hours=within_hours)

        if self.user is None:
            raise PermissionDenied("You must be logged in.")

        if self.user.role == "patient":
            appointments = self.repo.find("appointments", patient_id=self.user.id)

        elif self.user.role == "mhwp":
            appointments = self.repo.find("appointments", mhwp_id=self.user.id)

        else:
            raise PermissionDenied(
                "Only patients and MHWPs can view upcoming appointments."
            )

        result = []

        for appointment_data in appointments:
            appointment_start = datetime_from_str(appointment_data["start"])

            if (
                now < appointment_start < end
                and appointment_data["status"] != "CANCELLED"
            ):
                result.append(Appointment.from_dict(appointment_data))

        result.sort(key=lambda appointment: appointment.start)

        return result

    def _check_conflict(self, mhwp_id: int, start: datetime) -> None:
        appointments = self.repo.find("appointments", mhwp_id=mhwp_id)
        new_end = start + timedelta(hours=1)

        for appointment in appointments:
            appointment_start = datetime_from_str(appointment["start"])
            appointment_end = datetime_from_str(appointment["end"])
            if (
                start < appointment_end
                and new_end > appointment_start
                and appointment["status"] != "CANCELLED"
            ):
                raise AlreadyExists("There is already an overlapping appointment.")

    #                 raise ValueError("There is already an overlapping appointment.")

    def _notify(
        self, appt: Appointment, event: str, previous_start: str | None = None
    ) -> None:
        patient_data = self.repo.get("users", appt.patient_id)
        mhwp_data = self.repo.get("users", appt.mhwp_id)
        if (
            patient_data is None
            or patient_data.get("role") != "patient"
            or mhwp_data is None
            or mhwp_data.get("role") != "mhwp"
        ):
            raise NotFound("Could not find both appointment email recipients.")

        patient = user_from_dict(patient_data)
        mhwp = user_from_dict(mhwp_data)
        if not isinstance(patient, Patient) or not isinstance(mhwp, MHWP):
            raise NotFound("Could not find both appointment email recipients.")
        self.last_notification_statuses = self.email_service.notify_appointment(
            appt, event, patient, mhwp, previous_start=previous_start, actor=self.user
        )


# ============================================================
# TODO — BOOKINGSERVICE: FINAL TESTING AND INTEGRATION
# ============================================================
#
# IMPLEMENTATION:
# [x] week_slots()
# [x] for_patient()
# [x] for_mhwp()
# [x] pending_for_mhwp()
# [x] _check_conflict()
# [x] confirm()
# [x] cancel()
# [x] request()
# [x] reschedule()
# [x] upcoming()
#
# REMAINING WORK:
#
# [ ] 1. Comprehensive automated tests
#     - Convert manual tests into pytest tests with assertions.
#     - Test invalid dates, times, permissions, and statuses.
#     - Test overlap boundaries and cancelled appointments.
#     - Use isolated temporary repositories for tests.
#
# [ ] 2. Email notification integration
#     - Implement or connect EmailService.
#     - Confirm: notify patient and MHWP.
#     - Cancel: notify patient and MHWP.
#     - Reschedule: one notification containing old/new times.
#     - Ensure email failures don't corrupt booking data.
#
# [ ] 3. Custom exceptions
#     - Review app/utils/errors.py.
#     - Use InvalidState for invalid status transitions.
#     - Align exception behavior with project requirements.
#
# [ ] 4. Booking validation and security
#     - Handle missing patient records in request().
#     - Check valid MHWP assignments.
#     - Enforce working days if required by specification.
#     - Reject nonzero seconds/microseconds in slot times.
#     - Validate negative/zero within_hours in upcoming().
#     - Verify role-specific ownership permissions.
#     - Sort upcoming appointments chronologically.
#
# [ ] 5. Rescheduling reliability
#     - Ensure original booking remains safe if creation fails.
#     - Ensure no duplicate active appointments after failure.
#     - Consider an atomic repository operation.
#
# [ ] 6. Integration testing
#     - Check compatibility with main.py and login sessions.
#     - Connect BookingService to patient/MHWP interfaces.
#     - Test complete request -> confirm -> reschedule flow.
#     - Test cancellation and persistence after restart.
#     - Verify behavior against the assignment specification.
#
# ============================================================

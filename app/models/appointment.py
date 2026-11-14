"""P1: appointment model fields and conversion interfaces."""

from __future__ import annotations


class Appointment:
    """An appointment between a patient and an MHWP."""
    REQUESTED = 'REQUESTED'
    CONFIRMED = 'CONFIRMED'
    CANCELLED = 'CANCELLED'

    def __init__(
        self,
        patient_id: int,
        mhwp_id: int,
        start: str,
        end: str,
        status: str = 'REQUESTED',
        cancelled_by: int | None = None,
        reason: str = '',
        appointment_id: int | None = None,
    ) -> None:
        """Initialise an appointment; start and end use YYYY-MM-DDTHH:MM strings."""
        self.id = appointment_id
        self.patient_id = patient_id
        self.mhwp_id = mhwp_id
        self.start = start                # text, e.g. "2026-11-12T14:00"
        self.end = end                    # text, same format as start
        self.status = status              # REQUESTED, CONFIRMED or CANCELLED
        self.cancelled_by = cancelled_by  # id of the user who cancelled, or None
        self.reason = reason              # reason for cancelling, may be empty

    def to_dict(self) -> dict:
        """This appointment as a dictionary, ready to be saved."""
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "mhwp_id": self.mhwp_id,
            "start": self.start,
            "end": self.end,
            "status": self.status,
            "cancelled_by": self.cancelled_by,
            "reason": self.reason,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Appointment:
        """Make an appointment from a dictionary saved with to_dict()."""
        return cls(data["patient_id"], data["mhwp_id"], data["start"], data["end"],
                   status=data["status"], cancelled_by=data["cancelled_by"],
                   reason=data["reason"], appointment_id=data["id"])

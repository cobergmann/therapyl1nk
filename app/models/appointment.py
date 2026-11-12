"""P1 skeleton: appointment model fields and conversion interfaces."""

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
        raise NotImplementedError

    def to_dict(self) -> dict:
        """This appointment as a dictionary, ready to be saved."""
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data: dict) -> Appointment:
        """Make an appointment from a dictionary saved with to_dict()."""
        raise NotImplementedError

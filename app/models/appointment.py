"""Appointments (P-e, M-a, M-b). Every slot is 60 minutes; start and end are both stored."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from app.models.base import Record
from app.utils import dates
from app.utils.constants import Status

__all__ = ["Appointment", "Status"]   # Status is re-exported for convenience


@dataclass
class Appointment(Record):
    patient_id: int
    mhwp_id: int
    start: str                          # "2026-11-12T14:00:00", always on the hour
    end: str                            # start + 60 minutes
    status: str = Status.REQUESTED      # REQUESTED -> CONFIRMED or CANCELLED
    cancelled_by: Optional[int] = None  # id of the user who cancelled
    reason: str = ""                    # optional cancellation reason
    created_at: str = ""
    id: Optional[int] = None

    @property
    def start_dt(self) -> datetime:
        return dates.parse_datetime(self.start)

    @property
    def end_dt(self) -> datetime:
        return dates.parse_datetime(self.end)

    @property
    def is_active(self) -> bool:
        """REQUESTED or CONFIRMED, i.e. it still takes up its slot."""
        return self.status != Status.CANCELLED

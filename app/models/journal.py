"""Journal entries (P-c): free text saved with the date and time of saving."""

from dataclasses import dataclass
from typing import Optional

from app.models.base import Record


@dataclass
class JournalEntry(Record):
    patient_id: int
    timestamp: str           # "2026-11-09T21:14:00", set when the entry is saved
    text: str                # up to 5000 characters; may contain line breaks
    id: Optional[int] = None

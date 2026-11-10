"""Mood of the day (P-b): one entry per patient per day, level 1-6 from Figure 1."""

from dataclasses import dataclass
from typing import Optional

from app.models.base import Record
from app.utils.constants import MOOD_LEVELS


@dataclass
class MoodEntry(Record):
    patient_id: int
    date: str                # "YYYY-MM-DD"; (patient_id, date) is unique
    level: int               # 1-6, see constants.MOOD_LEVELS
    comment: str = ""
    created_at: str = ""
    id: Optional[int] = None

    @property
    def name(self) -> str:
        """"Low" for level 3."""
        return MOOD_LEVELS[self.level][0]

    @property
    def colour(self) -> str:
        """"orange" for level 3."""
        return MOOD_LEVELS[self.level][1]

    @property
    def label(self) -> str:
        """"Low (orange)" for level 3."""
        return f"{self.name} ({self.colour})"

"""P1: mood model fields and conversion interfaces."""

from __future__ import annotations


class MoodEntry:
    """A patient's mood on one day."""

    def __init__(
        self,
        patient_id: int,
        date: str,
        level: int,
        comment: str = '',
        mood_id: int | None = None,
    ) -> None:
        """Initialise a mood entry; date is a YYYY-MM-DD string."""
        self.id = mood_id
        self.patient_id = patient_id
        self.date = date             # text, e.g. "2026-11-09"
        self.level = level           # 1 (worst) to 6 (best), Figure 1 of the brief
        self.comment = comment       # may be empty

    def to_dict(self) -> dict:
        """This mood entry as a dictionary, ready to be saved."""
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "date": self.date,
            "level": self.level,
            "comment": self.comment,
        }

    @classmethod
    def from_dict(cls, data: dict) -> MoodEntry:
        """Make a mood entry from a dictionary saved with to_dict()."""
        return cls(data["patient_id"], data["date"], data["level"],
                   comment=data["comment"], mood_id=data["id"])

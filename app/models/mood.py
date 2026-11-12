"""P1 skeleton: mood model fields and conversion interfaces."""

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
        raise NotImplementedError

    def to_dict(self) -> dict:
        """This mood entry as a dictionary, ready to be saved."""
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data: dict) -> MoodEntry:
        """Make a mood entry from a dictionary saved with to_dict()."""
        raise NotImplementedError

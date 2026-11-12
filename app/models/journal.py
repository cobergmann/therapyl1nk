"""P1 skeleton: journal model fields and conversion interfaces."""

from __future__ import annotations


class JournalEntry:
    """One entry in a patient's journal."""

    def __init__(
        self,
        patient_id: int,
        timestamp: str,
        text: str,
        entry_id: int | None = None,
    ) -> None:
        """Initialise a journal entry; timestamp is a YYYY-MM-DDTHH:MM string."""
        raise NotImplementedError

    def to_dict(self) -> dict:
        """This journal entry as a dictionary, ready to be saved."""
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data: dict) -> JournalEntry:
        """Make a journal entry from a dictionary saved with to_dict()."""
        raise NotImplementedError

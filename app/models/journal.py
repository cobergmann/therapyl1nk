"""P1: journal model fields and conversion interfaces."""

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
        self.id = entry_id
        self.patient_id = patient_id
        self.timestamp = timestamp   # date and time it was saved, e.g. "2026-11-09T21:14"
        self.text = text

    def to_dict(self) -> dict:
        """This journal entry as a dictionary, ready to be saved."""
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "timestamp": self.timestamp,
            "text": self.text,
        }

    @classmethod
    def from_dict(cls, data: dict) -> JournalEntry:
        """Make a journal entry from a dictionary saved with to_dict()."""
        return cls(data["patient_id"], data["timestamp"], data["text"], entry_id=data["id"])

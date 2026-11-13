from __future__ import annotations

from app.models.user import Patient
from app.services.base import BaseService


class MHWPService(BaseService):
    def my_patients(self) -> list[Patient]:
        """Return patients allocated to this MHWP."""
        raise NotImplementedError

    def set_conditions(self, patient_id: int, conditions: list[str]) -> Patient:
        """Validate and save conditions for an allocated patient."""
        raise NotImplementedError

    def add_note(self, patient_id: int, text: str) -> Patient:
        """Append a dated, attributed note to an allocated patient's record."""
        raise NotImplementedError

    def record(self, patient_id: int) -> dict:
        """Return patient details, conditions, notes, recent moods and assessment history."""
        raise NotImplementedError

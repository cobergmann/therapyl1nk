"""MHWP features M-c (add to a patient's record) and M-d (conditions list) (P6).

Conditions and notes are stored inside the patient record (Patient.conditions,
Patient.notes) - see schema.md.
"""

from typing import List

from app.models.user import Patient
from app.services.base import BaseService


class MHWPService(BaseService):
    """For the logged-in MHWP, and only for their own patients
    (PermissionDenied otherwise). Every write starts with self._require_active()."""

    def my_patients(self) -> List[Patient]:
        """The patients allocated to this MHWP, by id."""
        raise NotImplementedError("P6: MHWPService.my_patients")

    def set_conditions(self, patient_id: int, conditions: List[str]) -> Patient:
        """M-d: replace the patient's conditions with these NAMES, checked by
        validators.validate_conditions (no free text). The menu turns the numbers
        the user typed into names before calling this."""
        raise NotImplementedError("P6: MHWPService.set_conditions (M-d)")

    def add_note(self, patient_id: int, text: str) -> dict:
        """M-c: append {"date": dates.today_str(), "author": <this MHWP's full name>,
        "text": text} to the patient's notes and return it. Text 1-1000 characters.
        Notes are never edited or deleted."""
        raise NotImplementedError("P6: MHWPService.add_note (M-c)")

    def record(self, patient_id: int) -> dict:
        """Everything the record screen needs, in one call:
        {"patient": Patient, "conditions": [str], "notes": [dict],
         "recent_moods": [MoodEntry] (last 14 days, oldest first)}"""
        raise NotImplementedError("P6: MHWPService.record")

"""Patient features P-a (profile), P-b (mood), P-c (journal) (P3)."""

from typing import List, Optional

from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.user import MHWP, Patient
from app.services.base import BaseService


class PatientService(BaseService):
    """For the logged-in patient (self.user). Every write starts with self._require_active().
    Dates and times come from app.utils.dates (dates.today_str(), dates.now_str())."""

    def update_profile(self, first_name: Optional[str] = None, last_name: Optional[str] = None,
                       email: Optional[str] = None,
                       emergency_email: Optional[str] = None) -> Patient:
        """P-a: change your own name, email and emergency contact email.
        None means unchanged; every other value goes through its validator.
        Username and role cannot change. Saves at once, then puts the updated
        Patient into self.session.user so the menus show the new name."""
        raise NotImplementedError("P3: PatientService.update_profile (P-a)")

    def mood_today(self) -> Optional[MoodEntry]:
        """Today's mood entry for this patient, or None."""
        raise NotImplementedError("P3: PatientService.mood_today")

    def log_mood(self, level: int, comment: str = "", overwrite: bool = False) -> MoodEntry:
        """P-b: save today's mood, level 1-6 (Figure 1), with an optional comment
        (at most 500 characters). One entry per day: raises AlreadyExists if there
        is one and overwrite is False; with overwrite=True the existing entry is
        updated in place (same id)."""
        raise NotImplementedError("P3: PatientService.log_mood (P-b)")

    def list_moods(self, days: int = 30) -> List[MoodEntry]:
        """This patient's entries from the last `days` days, oldest first."""
        raise NotImplementedError("P3: PatientService.list_moods")

    def add_journal(self, text: str) -> JournalEntry:
        """P-c: save a journal entry stamped with the current date and time.
        Raises ValidationError if the text is empty (the menu already deals with
        that; this is a second line of defence) or longer than 5000 characters."""
        raise NotImplementedError("P3: PatientService.add_journal (P-c)")

    def list_journals(self) -> List[JournalEntry]:
        """This patient's journal entries, newest first."""
        raise NotImplementedError("P3: PatientService.list_journals")

    def my_mhwp(self) -> Optional[MHWP]:
        """The MHWP this patient is allocated to, or None."""
        raise NotImplementedError("P3: PatientService.my_mhwp")

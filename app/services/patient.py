from typing import Optional

from app.services.base import BaseService
from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.user import MHWP, Patient


class PatientService(BaseService):
    def update_profile(self, first_name=None, last_name=None, email=None, emergency_email=None) -> Patient: 
        """Update the profile of the patient with the provided information. If a field is not provided, it will not be updated.
            Each field is validated before updating. If the email or emergency_email is provided, it will be validated to ensure it is a valid email address."""
        raise NotImplementedError

    def mood_today(self) -> Optional[MoodEntry]:
        """Return the most recent mood entry for today, or None if there is no entry for today."""
        raise NotImplementedError

    def log_mood(self, level: int, comment: str = "", overwrite: bool = False) -> MoodEntry:
        """Log a mood entry for today. If an entry already exists for today, it will be overwritten if overwrite is True, otherwise a new entry will be created."""
        raise NotImplementedError

    def list_moods(self, days: int = 30) -> list[MoodEntry]:
        """Return a list of mood entries for the past 'days' days, including today. If days is not provided, it defaults to 30."""
        raise NotImplementedError

    def add_journal(self, text: str) -> JournalEntry:
        """Add a journal entry for today. If an entry already exists for today, it will be overwritten.
           Empty text will be validated."""
        raise NotImplementedError   

    def list_journals(self) -> list[JournalEntry]:
        """Return a list of journal entries. Most recents first."""
        raise NotImplementedError

    def my_mhwp(self) -> Optional[MHWP]:
        """Return the MHWP assigned to the patient, or None if no MHWP is assigned."""
        raise NotImplementedError

    def crisis_check(self, level: int) -> Optional[str]:
        """Return a crisis message if the level is above a certain threshold, otherwise return None.
           (Extension) Return CRISIS_TEXT at/below the threshold."""
        raise NotImplementedError
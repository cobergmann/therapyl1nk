from typing import Optional

from app.services.base import BaseService
from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.user import MHWP, Patient, user_from_dict
from app.utils.dates import today_str
from app.utils.errors import NotFound
from app.utils.validators import validate_email, validate_name


class PatientService(BaseService): #PS inherits from BS, gives attrs: self.repo, self.session, self.user, self._require_role, self._require_active
    def __init__(self, repo, session):
        super().__init__(repo, session) #Runs parent constructor first from BS
        self._require_role("patient") #BS.require_role raises PermissionDenied unless self.user.role == "patient"
                                      #User.role comes from Role class attr in models.users. Stops admin/MHWP from using patient-only features.

    def update_profile(self, first_name=None, last_name=None, email=None, emergency_email=None) -> Patient:
        """Update the profile of the patient with the provided information. If a field is not provided,
        it will not be updated. Each field is validated before updating. If the email or emergency_email
        is provided, it will be validated to ensure it is a valid email address."""

        self._require_active() #user can be disabled but still login.
                               #Requires self._require_active from the BS
        
        changes = {} #Holds only fields that pass validation {field_name: clean_value}
        if first_name is not None: #"Not None" instead of "if first_name" because empty string is "PROVIDED". Then validate_name("") raises "Name cannot be empty."
            changes['first_name'] = validate_name(first_name)

        if last_name is not None:
            changes['last_name'] = validate_name(last_name) #After validation by validators.py, cleaned values stored under same name as the Patient attr in models/user.py
                                                            #so setattr can use it later.
        if email is not None:
            changes['email'] = validate_email(email)

        if emergency_email is not None:
            changes['emergency_email'] = validate_email(emergency_email)


        #Reloads user record from disk. repo.get calls
        record = self.repo.get("users", self.user.id)
        if record is None:
            raise NotFound("Account no longer exists.")

        patient = user_from_dict(record) 

        for field, value in changes.items():
            setattr(patient, field, value)  #Apply validated changes.

        self.repo.update("users", patient.to_dict()) #Persist. Turn patient obj to dict. Checks and saves updates to user.json atomically.

        for field, value in changes.items():
            setattr(self.user, field, value)   #Update in-mem session user.

        return patient



    def mood_today(self) -> Optional[MoodEntry]:
        """Return the most recent mood entry for today, or None if there is no entry for today."""
        records = self.repo.find("moods", patient_id = self.user.id, date = today_str())
        if not records:
            return None
        latest = max(records, key=lambda record: record["id"])
        return MoodEntry.from_dict(latest)
    

    def log_mood(self, level: int, comment: str = "", overwrite: bool = False) -> MoodEntry:
        """Log a mood entry for today. If an entry already exists for today, it will be overwritten if
        overwrite is True, otherwise a new entry will be created."""
        raise NotImplementedError

    def list_moods(self, days: int = 30) -> list[MoodEntry]:
        """Return a list of mood entries for the past 'days' days, including today. If days is not provided,
        it defaults to 30."""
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
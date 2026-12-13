from datetime import timedelta
from pathlib import Path
from typing import Optional

from app.services.base import BaseService
from app.services.email import EmailService
from app.models.assessment import Assessment
from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.user import MHWP, Patient, user_from_dict
from app.utils.constants import DATE_FMT, CRISIS_TEXT, CRISIS_MOOD_THRESHOLD
from app.utils.dates import date_from_str, now_str, today_str
from app.utils.errors import AlreadyExists, NotFound, PermissionDenied, ValidationError
from app.utils.validators import validate_email, validate_int, validate_mood_level, validate_name, validate_text


class PatientService(BaseService):
    def __init__(self, repo, session, email_service: EmailService | None = None):
        super().__init__(repo, session)
        self._require_role("patient")
        project_dir = Path(repo.data_folder).resolve().parent
        self.email_service = email_service or EmailService(
            repo, project_dir / "config.json", project_dir / "outbox"
        )

    def update_profile(self, first_name=None, last_name=None, email=None, emergency_email=None) -> Patient:
        """Update the profile of the patient with the provided information. If a field is not provided,
        it will not be updated. Each field is validated before updating. If the email or emergency_email
        is provided, it will be validated to ensure it is a valid email address."""

        self._require_active()
        
        changes = {}
        if first_name is not None:
            changes['first_name'] = validate_name(first_name)

        if last_name is not None:
            changes['last_name'] = validate_name(last_name)
        if email is not None:
            changes['email'] = validate_email(email)

        if emergency_email is not None:
            changes['emergency_email'] = validate_email(emergency_email)


        record = self.repo.get("users", self.user.id)
        if record is None:
            raise NotFound("Account no longer exists.")

        patient = user_from_dict(record) 

        for field, value in changes.items():
            setattr(patient, field, value)

        self.repo.update("users", patient.to_dict(), actor=self.user)

        for field, value in changes.items():
            setattr(self.user, field, value)

        return patient


    def mood_today(self) -> Optional[MoodEntry]:
        """Return the most recent mood entry for today, or None if there is no entry for today."""
        records = self.repo.find("moods", patient_id = self.user.id, date = today_str())
        if not records:
            return None
        latest = max(records, key=lambda record: record["id"])
        return MoodEntry.from_dict(latest)
    

    def log_mood(self, level: int, comment: str = "", overwrite: bool = False) -> MoodEntry:
        """Log today's mood (one entry per day). Raises AlreadyExists if today already has an
        entry and overwrite is False; if overwrite is True the existing entry is updated."""
        self._require_active()
        level = validate_mood_level(level)
        comment = validate_text(comment or "", 500)
        existing = self.mood_today()

        if existing is not None and not overwrite:
            raise AlreadyExists("You have already logged your mood today.")

        if existing is not None: # overwrite=True: change the SAME record (keeps its id, so still one row per day).
            existing.level = level
            existing.comment = comment
            self.repo.update("moods", existing.to_dict(), actor=self.user)
            return existing

        entry = MoodEntry(self.user.id, today_str(), level, comment)
        
        entry.id = self.repo.add("moods", entry.to_dict(), actor=self.user)
        return entry
            

    def list_moods(self, days: int = 30) -> list[MoodEntry]:
        """Return a list of mood entries for the past 'days' days, including today. If days is not provided,
        it defaults to 30."""

        days = validate_int(days, lo = 1)

        today = date_from_str(today_str())

        first_day = (today - timedelta(days=days-1)).strftime(DATE_FMT  )
        last_day = today.strftime(DATE_FMT)

        records = self.repo.find("moods", patient_id = self.user.id)

        in_range = [r for r in records if first_day <= r["date"] <= last_day]
        in_range.sort(key=lambda r: (r["date"], r["id"]), reverse=True)
        return [MoodEntry.from_dict(r) for r in in_range]

    def add_journal(self, text: str) -> JournalEntry:
        """Add a journal entry stamped with the current date and time. A patient may write
           several entries per day; each one is appended. Empty text raises ValidationError.
        """
        self._require_active()             

        text = validate_text(text, 5000)

        # So the empty check is ours to do. The menu already handles "press Enter to cancel";
        # this is the second line of defence if the service is called some other way.
        if not text:
            raise ValidationError("A journal entry cannot be empty.")

        entry = JournalEntry(self.user.id, now_str(), text)

        entry.id = self.repo.add("journals", entry.to_dict(), actor=self.user)
        return entry  

    def list_journals(self) -> list[JournalEntry]:
        """Return a list of journal entries. Most recents first."""
        # Read method: no guard. patient_id filter = a patient only ever sees their own entries.
        records = self.repo.find("journals", patient_id=self.user.id)

        records.sort(key=lambda r: (r["timestamp"], r["id"]), reverse=True)

        return [JournalEntry.from_dict(r) for r in records]

    def my_mhwp(self) -> Optional[MHWP]:
        """Return the MHWP assigned to the patient, or None if no MHWP is assigned."""

        # Reload from disk (see update_profile): self.user is a login-time snapshot, so its
        # mhwp_id may be out of date if the admin has allocated someone since.
        record = self.repo.get("users", self.user.id)
        if record is None:
            raise NotFound("Account no longer exists.")
        patient = user_from_dict(record)

        if patient.mhwp_id is None:
            return None

        mhwp_record = self.repo.get("users", patient.mhwp_id)

        if mhwp_record is None or mhwp_record["role"] != MHWP.ROLE:
            return None

        return user_from_dict(mhwp_record)

    def crisis_check(self, level: int) -> Optional[str]:
        """Return a crisis message if the level is at or below a certain threshold, otherwise return None."""
        if level <= CRISIS_MOOD_THRESHOLD:
            return CRISIS_TEXT
        else:
            return None


    def notify_mhwp_of_crisis(self, entry: MoodEntry) -> Optional[str]:
        """Notify the assigned MHWP that a low mood entry has been logged."""
        mhwp = self.my_mhwp()
        if mhwp is None:
            return None
        subject = "TherapyLink: Patient Crisis Alert"
        body = (
            f"Dear {mhwp.full_name()},\n\n"
            f"Patient {self.user.full_name()} has logged a mood level of {entry.level} out of 6 on {entry.date}.\n"
            f"Please reach out to them as soon as possible.\n\n"
            f"This is an automated TherapyLink notification. Please do not reply to this email."
        )
        return self.email_service.send(mhwp.email, subject, body)

    def notify_mhwp_of_phq9_crisis(self, assessment: Assessment) -> Optional[str]:
        """Notify the assigned MHWP about a PHQ-9 question 9 response of 2 or higher."""
        self._require_active()
        if assessment.patient_id != self.user.id:
            raise PermissionDenied("You can only notify your own assigned MHWP.")
        if assessment.kind != "PHQ9" or assessment.answers[8] < 1:
            raise ValidationError(
                "A PHQ-9 question 9 response of 2 or higher is required."
            )

        mhwp = self.my_mhwp()
        if mhwp is None:
            return None

        response = assessment.answers[8] + 1
        body = (
            f"Dear {mhwp.full_name()},\n\n"
            f"Patient {self.user.full_name()} completed a PHQ-9 with a response "
            f"of {response} out of 4 to question 9 on "
            f"{assessment.taken_at.replace('T', ' ')}.\n"
            "Please reach out to them as soon as possible.\n\n"
            "This is an automated TherapyLink notification. Please do not reply to this email."
        )
        return self.email_service.send(
            mhwp.email, "TherapyLink: Patient Crisis Alert", body
        )

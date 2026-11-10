"""Statistics for the MHWP dashboard (M-e) and the admin summary (A-e) (P5).

The functions at the top are pure: they take lists of records and return
numbers, with no repository access, so they can be written and tested with
fixtures before anybody else's feature exists. Use pandas here - the assessor's
machine has it (python main.py --check says whether yours does).
"""

from typing import List, Optional

from app.models.appointment import Appointment
from app.models.mood import MoodEntry
from app.models.user import Patient
from app.services.base import BaseService


def mood_frame(moods: List[MoodEntry]):
    """A pandas DataFrame with a sorted DatetimeIndex named "date" and one
    int64 column "level". No moods -> an empty frame with that shape."""
    raise NotImplementedError("P5: mood_frame")


def weekly_mean(frame):
    """Mean level per calendar week (Monday-Sunday): frame.resample("W")["level"].mean()."""
    raise NotImplementedError("P5: weekly_mean")


def rolling_mean(frame, days: int = 7) -> Optional[float]:
    """Mean level of the entries in the last `days` days up to the latest entry,
    rounded to 1 decimal place; None if there are no entries."""
    raise NotImplementedError("P5: rolling_mean")


def low_streak(frame, threshold: int = 2) -> int:
    """Counting back from the latest entry, how many entries in a row have level <= threshold."""
    raise NotImplementedError("P5: low_streak")


def trend(frame, days: int = 7) -> str:
    """"up", "down" or "flat": the mean of the last `days` days compared with the
    `days` before that (a difference under 0.5 counts as flat)."""
    raise NotImplementedError("P5: trend")


class AnalyticsService(BaseService):
    def patient_summary(self, patient: Patient, moods: List[MoodEntry],
                        appointments: List[Appointment]) -> dict:
        """One dashboard row. Takes the records; does not fetch them.
        {"patient": Patient, "last_mood": Optional[int], "avg7": Optional[float],
         "low_streak": int, "next_appointment": Optional[datetime]}
        Missing data is None (the menu shows "-"). next_appointment is the earliest
        CONFIRMED or REQUESTED start after dates.now()."""
        raise NotImplementedError("P5: AnalyticsService.patient_summary (M-e)")

    def dashboard(self, mhwp_id: int) -> List[dict]:
        """M-e: one patient_summary() row per patient of this MHWP, by patient id.
        Fetches the patients, moods and appointments itself."""
        raise NotImplementedError("P5: AnalyticsService.dashboard (M-e)")

    def admin_summary(self) -> dict:
        """A-e: {"patients": int, "mhwps": int, "unallocated": int, "disabled": int,
                 "per_mhwp": [{"mhwp": MHWP, "patients": int, "confirmed_this_week": int}]}
        "This week" is Monday to Sunday (dates.week_bounds(dates.now()))."""
        raise NotImplementedError("P5: AnalyticsService.admin_summary (A-e)")

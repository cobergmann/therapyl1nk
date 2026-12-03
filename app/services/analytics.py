"""Mood statistics, the MHWP dashboard and the admin summary."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path

from app.models.assessment import Assessment
from app.models.mood import MoodEntry
from app.models.user import Patient, user_from_dict
from app.services.base import BaseService
from app.utils.constants import DATETIME_FMT, LOW_MOOD_THRESHOLD, LOW_STREAK_DAYS
from app.utils.errors import AppError, NotFound

# Risk score, highest first. Printed on the dashboard; not a diagnosis.
# Item 9 is the PHQ-9 self-harm answer (0-3). One step on it is worth more
# than a day of low mood, and "nearly every day" (3) outweighs mood alone.
# An upward trend adds nothing, so it cannot hide the other signals.
PHQ9_ITEM9_WEIGHT = 8
LOW_STREAK_WEIGHT = 2
LOW_STREAK_CAP_DAYS = 7
TREND_DOWN_POINTS = 4
MISSED_WEIGHT = 3
MISSED_CAP = 3


def _pandas():
    """Import pandas when a calculation needs it."""
    try:
        import pandas as pd
    except ImportError as error:
        raise ImportError(
            "Pandas is required for mood statistics. "
            "Install it with: python -m pip install numpy pandas"
        ) from error
    return pd


def mood_frame(moods: list[MoodEntry]):
    """Return a DataFrame indexed by date with one column, level."""
    pd = _pandas()
    if not moods:
        frame = pd.DataFrame({"level": pd.Series(dtype="float64")})
        frame.index = pd.DatetimeIndex([], name="date")
        return frame
    rows = [{"date": pd.to_datetime(mood.date), "level": mood.level} for mood in moods]
    frame = pd.DataFrame(rows).sort_values("date")
    frame = frame.drop_duplicates("date", keep="last").set_index("date")
    frame.index.name = "date"
    return frame


def weekly_mean(df):
    """Mean level for each week. Empty input returns an empty Series."""
    pd = _pandas()
    if df.empty:
        return pd.Series(dtype="float64")
    return df.sort_index().resample("W")["level"].mean()


def rolling_mean(df, days: int = 7) -> float:
    """Mean level over the last `days` calendar days, ending on the latest entry."""
    window = _recent(df, days)
    if window.empty:
        return 0.0
    return float(window["level"].mean())


def longest_low_streak(df, threshold: int = LOW_MOOD_THRESHOLD) -> int:
    """The longest run of consecutive calendar days at or below `threshold`."""
    if df.empty:
        return 0
    best = 0
    current = 0
    previous = None
    for timestamp, row in df.sort_index().iterrows():
        day = timestamp.date()
        consecutive = previous is not None and (day - previous).days == 1
        if row["level"] <= threshold and (previous is None or consecutive):
            current += 1
        elif row["level"] <= threshold:
            current = 1
        else:
            current = 0
        if current > best:
            best = current
        previous = day
    return best


def risk_parts(
    low_streak_days: int,
    mood_trend: str,
    phq9_item9: int | None,
    missed_appointments: int,
) -> dict:
    """The four weighted parts of a risk score, after the caps.

    Keys: item9, item9_points, streak_days, streak_points, trend, trend_points,
    missed, missed_points. A missing PHQ-9 counts as item 9 of 0. Only a
    downward trend has points. The streak and the missed count are capped.
    """
    item = 0 if phq9_item9 is None else phq9_item9
    streak_days = min(max(low_streak_days, 0), LOW_STREAK_CAP_DAYS)
    missed = min(max(missed_appointments, 0), MISSED_CAP)
    return {
        "item9": item,
        "item9_points": item * PHQ9_ITEM9_WEIGHT,
        "streak_days": streak_days,
        "streak_points": streak_days * LOW_STREAK_WEIGHT,
        "trend": mood_trend,
        "trend_points": TREND_DOWN_POINTS if mood_trend == "down" else 0,
        "missed": missed,
        "missed_points": missed * MISSED_WEIGHT,
    }


def risk_score(
    low_streak_days: int,
    mood_trend: str,
    phq9_item9: int | None,
    missed_appointments: int,
) -> int:
    """Points for who to look at first. Higher means sooner.

    `phq9_item9` is the latest PHQ-9 answer 9, or None when none is saved.
    None counts as 0. Only a downward trend adds points. The streak and the
    missed-appointment count are capped so one signal cannot grow without limit.
    """
    parts = risk_parts(low_streak_days, mood_trend, phq9_item9, missed_appointments)
    return (
        parts["item9_points"]
        + parts["streak_points"]
        + parts["trend_points"]
        + parts["missed_points"]
    )


def format_risk_weights() -> str:
    """The weights, the caps, what each input means, and the disclaimer."""
    return (
        "Ranked by risk score, highest first.\n"
        f"score = PHQ-9 item 9 x {PHQ9_ITEM9_WEIGHT}\n"
        f"      + low-mood streak x {LOW_STREAK_WEIGHT}, at most {LOW_STREAK_CAP_DAYS} days\n"
        f"      + {TREND_DOWN_POINTS} when the 7-day mood trend is down\n"
        f"      + missed appointments x {MISSED_WEIGHT}, at most {MISSED_CAP}\n"
        "PHQ-9 item 9 is the latest answer, from 0 to 3. No PHQ-9 yet counts as 0.\n"
        "A missed appointment is a past booking cancelled by the patient.\n"
        "An upward or flat trend adds nothing, so it cannot cancel the other points.\n"
        "For information only, not a diagnosis."
    )


def format_trend_summary(summary: dict) -> str:
    """The 7-day and 30-day averages, the longest low streak, and the trend.

    The last line says this is for information only, not a diagnosis.
    """
    if summary.get("last_mood") is None:
        return "No mood entries yet.\nFor information only, not a diagnosis."
    longest = summary.get("longest_streak", 0)
    unit = "day" if longest == 1 else "days"
    return (
        f"7-day average {summary['avg7']:.1f}, "
        f"30-day average {summary['avg30']:.1f}, "
        f"longest low-mood streak {longest} {unit}, "
        f"trend: {summary['trend']}\n"
        "For information only, not a diagnosis."
    )


def low_streak(df, threshold: int = LOW_MOOD_THRESHOLD) -> int:
    """Count back from the latest day while each day is at or below `threshold`.

    A missing calendar day ends the streak.
    """
    if df.empty:
        return 0
    ordered = df.sort_index()
    streak = 0
    previous = None
    for timestamp, row in reversed(list(ordered.iterrows())):
        day = timestamp.date()
        if previous is not None and (previous - day).days != 1:
            break
        if row["level"] > threshold:
            break
        streak += 1
        previous = day
    return streak


def trend(df, days: int = 7) -> str:
    """Return "up", "down" or "flat" for the last `days` calendar days.

    The newer half of that window is compared with the older half.
    """
    window = _recent(df, days)
    if len(window) < 2:
        return "flat"
    midpoint = len(window) // 2
    older = float(window["level"].iloc[:midpoint].mean())
    newer = float(window["level"].iloc[midpoint:].mean())
    if newer > older:
        return "up"
    if newer < older:
        return "down"
    return "flat"


def _recent(df, days: int):
    """Rows from the latest entry back across `days` calendar days."""
    if df.empty or days < 1:
        return df.iloc[0:0]
    pd = _pandas()
    ordered = df.sort_index()
    end = ordered.index.max()
    start = end - pd.Timedelta(days=days - 1)
    return ordered.loc[start:end]


class AnalyticsService(BaseService):
    """Read-only statistics for the admin summary and the MHWP dashboard."""

    def patient_summary(self, patient_id: int) -> dict:
        """Return one dashboard row for this patient.

        Keys: patient_id, name, last_mood, avg7, avg30, low_streak,
        longest_streak, trend, next_appointment, phq9_item9,
        missed_appointments, risk_score. last_mood is a MoodEntry or None.
        avg7 and avg30 are None when the patient has no moods. low_streak
        counts back from the latest day. longest_streak is the longest run
        in the history. next_appointment is a saved appointment dictionary,
        or None. phq9_item9 is the latest PHQ-9 answer 9, or None.
        missed_appointments counts past bookings this patient cancelled.
        risk_score is risk_score() of those inputs.
        """
        record = self.repo.get("users", patient_id)
        name = ""
        if record is not None:
            name = record.get("first_name", "") + " " + record.get("last_name", "")
            name = name.strip()
        moods = self.patient_moods(patient_id)
        summary = {
            "patient_id": patient_id,
            "name": name,
            "last_mood": None,
            "avg7": None,
            "avg30": None,
            "low_streak": 0,
            "longest_streak": 0,
            "trend": "flat",
            "next_appointment": self._next_appointment(patient_id),
            "phq9_item9": self._latest_phq9_item9(patient_id),
            "missed_appointments": self._missed_appointments(patient_id),
        }
        if moods:
            frame = mood_frame(moods)
            summary["last_mood"] = moods[-1]
            summary["avg7"] = rolling_mean(frame, 7)
            summary["avg30"] = rolling_mean(frame, 30)
            summary["low_streak"] = low_streak(frame)
            summary["longest_streak"] = longest_low_streak(frame)
            summary["trend"] = trend(frame, 7)
        summary["risk_score"] = risk_score(
            summary["low_streak"],
            summary["trend"],
            summary["phq9_item9"],
            summary["missed_appointments"],
        )
        return summary

    def dashboard(self, mhwp_id: int) -> list[dict]:
        """M-e. One patient_summary for each patient allocated to this MHWP.

        Highest risk_score first. Equal scores put the lower 7-day average
        first. A patient with no moods yet comes after those who have an
        average. The same average is ordered by name, then id.
        """
        patients = self.repo.find("users", role="patient", mhwp_id=mhwp_id)
        rows = [self.patient_summary(user["id"]) for user in patients]
        rows.sort(key=lambda row: (
            -row["risk_score"],
            row["avg7"] is None,
            row["avg7"] if row["avg7"] is not None else 0,
            row["name"].casefold(),
            row["patient_id"],
        ))
        return rows

    def user_statistics(self) -> dict:
        """This function provides current user statistics.

        Statistics include the following:
        - Count of patients
        - Count of MHWPs
        - Count of unallocated patients
        - Count of disabled users

        Returns:
            A dict containing user statistics with {name: statistic}.
        """
        users = self.repo.get_all("users")
        patients = [user for user in users if user.get("role") == "patient"]
        mhwps = [user for user in users if user.get("role") == "mhwp"]
        mhwps.sort(key=lambda user: user.get("username", ""))
        return {
            "patients": len(patients),
            "mhwps": len(mhwps),
            "unallocated": len(
                [patient for patient in patients if patient.get("mhwp_id") is None]
            ),
            "disabled": len([user for user in users if user.get("is_disabled")]),
        }

    def allocation_statistics(self) -> list[dict]:
        """This function provides current allocation statistics.

        Statistics include the following:
        - Count of patients
        - An overload factor that compares an MHWP's patient load with the average

        Returns:
            A list of dicts containing the allocation statistics per MHWP.
        """
        users = self.repo.get_all("users")
        patients = [user for user in users if user.get("role") == "patient"]
        mhwps = [user for user in users if user.get("role") == "mhwp"]

        per_mhwp = []
        for mhwp in mhwps:
            per_mhwp.append(
                {
                    "name": (
                        mhwp.get("first_name", "") + " " + mhwp.get("last_name", "")
                    ).strip(),
                    "patients": len(
                        [
                            patient
                            for patient in patients
                            if patient.get("mhwp_id") == mhwp["id"]
                        ]
                    ),
                    "disabled": mhwp.get("is_disabled"),
                }
            )

        # The mean covers only the MHWPs who can take work, so a disabled
        # colleague neither lowers the bar nor is measured against it.
        active = [mhwp for mhwp in per_mhwp if not mhwp["disabled"]]
        average_caseload = (
            sum(mhwp["patients"] for mhwp in active) / len(active) if active else 0
        )
        for mhwp in per_mhwp:
            mhwp["overload_factor"] = (
                mhwp["patients"] / average_caseload if average_caseload else None
            )
        per_mhwp.sort(key=lambda mhwp: mhwp.get("patients"), reverse=True)

        return per_mhwp

    def booking_statistics(self) -> list[dict]:
        """This function provides booking statistics.

        Statistics include the following:
        - How many bookings have been confirmed this week
        - How many bookings have been confirmed all time
        - How many bookings have been confirmed within 24h

        Returns:
            A list of dicts containing the booking statistics per MHWP.
        """
        users = self.repo.get_all("users")
        mhwps = [user for user in users if user.get("role") == "mhwp"]

        per_mhwp = []
        for mhwp in mhwps:
            confirmed_appointments = self.repo.find(
                "appointments", mhwp_id=mhwp["id"], status="CONFIRMED"
            )
            total_appointments = len(confirmed_appointments)
            confirmed_within_a_day = 0
            confirmed_this_week = 0
            timed_appointments = 0
            if confirmed_appointments:
                start_of_week, end_of_week = _this_week(date.today())
                for appointment in confirmed_appointments:
                    requested_at = _parse_datetime(appointment.get("requested_at"))
                    confirmed_at = _parse_datetime(appointment.get("confirmed_at"))
                    appointment_start = _parse_datetime(appointment.get("start"))

                    # A record saved without the timestamps is left out of the wait
                    # figure rather than counted as an instant confirmation.
                    if requested_at is not None and confirmed_at is not None:
                        timed_appointments += 1
                        if confirmed_at - requested_at <= timedelta(hours=24):
                            confirmed_within_a_day += 1

                    if (
                        appointment_start is not None
                        and start_of_week <= appointment_start.date() <= end_of_week
                    ):
                        confirmed_this_week += 1

            per_mhwp.append(
                {
                    "name": (
                        mhwp.get("first_name", "") + " " + mhwp.get("last_name", "")
                    ).strip(),
                    "confirmed_this_week": confirmed_this_week,
                    "confirmed_all_time": total_appointments,
                    "confirmed_within_a_day": (
                        confirmed_within_a_day / timed_appointments
                        if timed_appointments
                        else None
                    ),
                }
            )

        return per_mhwp

    def alerts(self, mhwp_id: int) -> list[str]:
        """Patients whose low-mood streak has reached LOW_STREAK_DAYS.

        The wording is for information only, not a diagnosis.
        """
        messages = []
        for row in self.dashboard(mhwp_id):
            streak = row["low_streak"]
            if streak < LOW_STREAK_DAYS:
                continue
            unit = "day" if streak == 1 else "days"
            messages.append(
                f"Alert: {row['name']} has logged a low mood {streak} {unit} in a row. "
                "For information only, not a diagnosis."
            )
        return messages

    def email_alerts(self, mhwp_id: int) -> list[str]:
        """Email this MHWP about each current low-mood streak.

        One email is sent for each patient and latest mood date. A later login
        on the same day does not send that email again. Returns a short note
        for each email that was sent or saved to the outbox.
        """
        from app.services.email import EmailService

        mhwp = self.repo.get("users", mhwp_id)
        if mhwp is None or type(mhwp.get("email")) != str or mhwp["email"] == "":
            return []
        project_dir = Path(self.repo.data_folder).resolve().parent
        email = EmailService(
            self.repo,
            project_dir / "config.json",
            project_dir / "outbox",
        )
        notes = []
        for row in self.dashboard(mhwp_id):
            if row["low_streak"] < LOW_STREAK_DAYS or row["last_mood"] is None:
                continue
            subject = (
                f"TherapyLink low-mood alert: {row['name']} ({row['last_mood'].date})"
            )
            if self.repo.find("email_log", to=mhwp["email"], subject=subject):
                continue
            unit = "day" if row["low_streak"] == 1 else "days"
            body = (
                f"{row['name']} has logged a low mood {row['low_streak']} {unit} in a row "
                f"(level {LOW_MOOD_THRESHOLD} or below).\n"
                + format_trend_summary(row)
            )
            try:
                status = email.send(mhwp["email"], subject, body)
            except AppError:
                notes.append(f"Could not email {mhwp['email']} about {row['name']}.")
                continue
            if status == "sent":
                notes.append(f"Low-mood alert emailed to {mhwp['email']}.")
            else:
                notes.append(f"Low-mood alert for {row['name']} saved to the outbox.")
        return notes

    def patient_moods(self, patient_id: int) -> list[MoodEntry]:
        """This patient's moods, oldest first."""
        moods = [
            MoodEntry.from_dict(record)
            for record in self.repo.find("moods", patient_id=patient_id)
        ]
        moods.sort(key=lambda mood: mood.date)
        return moods

    def get_patient(self, patient_id: int) -> Patient:
        """The patient with this id."""
        record = self.repo.get("users", patient_id)
        if record is None or record.get("role") != "patient":
            raise NotFound("That patient does not exist.")
        return user_from_dict(record)

    def chart_dir(self) -> Path:
        """Folder where HTML mood charts are written."""
        return Path(self.repo.data_folder) / "exports"

    def _latest_phq9_item9(self, patient_id: int) -> int | None:
        """Answer 9 on the latest PHQ-9, or None when this patient has none.

        GAD-7 answers are ignored. A damaged PHQ-9 record raises DataFileError.
        """
        latest = None
        latest_key = None
        for record in self.repo.find("assessments", patient_id=patient_id):
            if record.get("kind") != "PHQ9":
                continue
            assessment = Assessment.from_dict(record)
            key = (assessment.taken_at, assessment.id)
            if latest_key is None or key > latest_key:
                latest = assessment
                latest_key = key
        if latest is None:
            return None
        return latest.answers[8]

    def _missed_appointments(self, patient_id: int) -> int:
        """Past appointments this patient cancelled.

        A practitioner cancellation is not a miss. A cancellation whose start
        is still in the future is not a miss. A past confirmed appointment is
        not a miss: attendance is not recorded.
        """
        count = 0
        now = datetime.now()
        for appointment in self.repo.find("appointments", patient_id=patient_id):
            if appointment.get("status") != "CANCELLED":
                continue
            if appointment.get("cancelled_by") != patient_id:
                continue
            start = _parse_datetime(appointment.get("start"))
            if start is None or start >= now:
                continue
            count += 1
        return count

    def _next_appointment(self, patient_id: int) -> dict | None:
        """The earliest future appointment that has not been cancelled."""
        chosen = None
        chosen_start = None
        now = datetime.now()
        for appointment in self.repo.find("appointments", patient_id=patient_id):
            if appointment.get("status") == "CANCELLED":
                continue
            start = _parse_datetime(appointment.get("start"))
            if start is None or start < now:
                continue
            if chosen_start is None or start < chosen_start:
                chosen = appointment
                chosen_start = start
        return chosen


def _this_week(today: date | None = None) -> tuple[date, date]:
    """Monday and Sunday of the week that contains today."""
    if today is None:
        today = date.today()
    start = today - timedelta(days=today.weekday())
    return start, start + timedelta(days=6)


def _parse_datetime(value: object) -> datetime | None:
    """Parse a stored YYYY-MM-DDTHH:MM value, or return None."""
    if not isinstance(value, str):
        return None
    try:
        return datetime.strptime(value, DATETIME_FMT)
    except ValueError:
        return None

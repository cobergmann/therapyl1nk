"""Demo data (P1). Every password is empty, as Note 1 of the brief requires.

Accounts: admin, mhwp1-mhwp3 and patient1-patient8. patient1-patient7 are
allocated to an MHWP; patient8 is not, so A-a has something to do. Patients 1-7
have about 30 days of moods (today is left empty for the demo); several have
journal entries, conditions and a note; every MHWP has appointments last week,
this week and in the next few working days, including requests to confirm.

The records depend only on `today`, so a test that passes a fixed date always
gets exactly the same data. Names and emails are made up (@example.com never
delivers mail), so a demo can never email a real person by accident.
"""

import random
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Dict, List, Optional

from app.models.appointment import Appointment
from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.user import MHWP, Admin, Patient
from app.storage.repository import Repository
from app.utils import dates
from app.utils.constants import (MOOD_MAX, MOOD_MIN, SLOT_MINUTES, WORK_DAYS, Collection, Role,
                                 Status)

RANDOM_SEED = 66   # COMP0066

# username, first name, last name, email
ADMIN = ("admin", "Sam", "Taylor", "admin@example.com")

# username, first name, last name, email, specialisation
MHWPS = [
    ("mhwp1", "Ben", "Jones", "ben.jones@example.com", "Cognitive behavioural therapy"),
    ("mhwp2", "Priya", "Shah", "priya.shah@example.com", "Counselling"),
    ("mhwp3", "Tom", "O'Neill", "tom.oneill@example.com", "Mindfulness-based therapy"),
]

# username, first name, last name, email, emergency contact, MHWP, conditions, mood pattern
PATIENTS = [
    ("patient1", "Alice", "Smith", "alice.smith@example.com", "john.smith@example.com",
     "mhwp1", ["Anxiety"], "falling"),
    ("patient2", "Omar", "Haddad", "omar.haddad@example.com", "leila.haddad@example.com",
     "mhwp1", ["Depression"], "low"),
    ("patient3", "Carl", "Wu", "carl.wu@example.com", "mei.wu@example.com",
     "mhwp1", [], "good"),
    ("patient4", "Dana", "Patel", "dana.patel@example.com", "raj.patel@example.com",
     "mhwp2", ["Stress", "Insomnia"], "rising"),
    ("patient5", "Emma-Rose", "Brown", "emma.brown@example.com", "kate.brown@example.com",
     "mhwp2", [], "steady"),
    ("patient6", "Chloé", "Martin", "chloe.martin@example.com", "luc.martin@example.com",
     "mhwp3", ["Panic disorder"], "variable"),
    ("patient7", "Grace", "Okafor", "grace.okafor@example.com", "ade.okafor@example.com",
     "mhwp3", ["Depression", "Anxiety"], "rising"),
    ("patient8", "Hugo", "Silva", "hugo.silva@example.com", "ana.silva@example.com",
     None, [], None),
]

# Mood pattern: (level 30 days ago, level yesterday, day-to-day wobble).
# "falling" also ends with three bad days, so the dashboard shows a low streak.
MOOD_PATTERNS = {
    "falling": (5, 2, 1),
    "low": (3, 3, 1),
    "good": (5, 5, 1),
    "rising": (2, 5, 1),
    "steady": (4, 4, 1),
    "variable": (4, 4, 2),
}
MOOD_DAYS = 30
SKIP_CHANCE = 0.15       # not every day gets logged
COMMENT_CHANCE = 0.35
JOURNAL_PATIENTS = ("patient1", "patient2", "patient3", "patient4", "patient6")

LOW_COMMENTS = [
    "Slept badly", "Long day, felt drained", "Anxious before work",
    "Hard to get out of bed", "Argument at home", "Skipped lunch again",
]
GOOD_COMMENTS = [
    "Good walk by the river", "Saw friends for dinner", "Productive day",
    "Calm evening", "Went to the gym", "Slept well for once",
]
JOURNAL_TEXTS = [
    "Walked by the river after work.\nFelt calmer than yesterday.",
    "Long day. Skipped lunch again and felt it in the afternoon.",
    "Tried the breathing exercise before the meeting. It helped a bit.",
    "Called my sister. We talked for an hour and I felt lighter afterwards.",
    "Could not sleep, kept going over the same worries.",
    "Cooked a proper dinner for the first time this week.",
    "Busy at work but I left on time and went for a run.",
    "Wrote down three things that went well today. Harder than it sounds.",
]
NOTE_TEXTS = [
    "First session. Discussed sleep routine and current stressors.",
    "Agreed a weekly check-in. Patient will try a short daily walk.",
    "Reviewed mood diary together. Introduced breathing exercises.",
]


def create_seed_data(repo, today: Optional[date] = None) -> None:
    """Fill an empty repository with the demo data described at the top of this file."""
    today = today or dates.today()
    rng = random.Random(RANDOM_SEED)
    joined = dates.to_str(datetime.combine(today - timedelta(days=60), time(9, 0)))

    # Users: admin and MHWPs first, so the patients can refer to their MHWP's id.
    username, first, last, email = ADMIN
    staff = [Admin(username=username, first_name=first, last_name=last, email=email,
                   created_at=joined).to_dict()]
    for username, first, last, email, specialisation in MHWPS:
        staff.append(MHWP(username=username, first_name=first, last_name=last, email=email,
                          specialisation=specialisation, created_at=joined).to_dict())
    mhwps = {u["username"]: u for u in repo.add_many(Collection.USERS, staff)
             if u["role"] == Role.MHWP}

    patients = []
    for username, first, last, email, emergency, mhwp_name, conditions, _ in PATIENTS:
        mhwp = mhwps.get(mhwp_name)
        notes = []
        if mhwp and conditions:
            notes.append({
                "date": dates.to_str(today - timedelta(days=14)),
                "author": f"{mhwp['first_name']} {mhwp['last_name']}",
                "text": rng.choice(NOTE_TEXTS),
            })
        patients.append(Patient(
            username=username, first_name=first, last_name=last, email=email,
            emergency_email=emergency, mhwp_id=mhwp["id"] if mhwp else None,
            conditions=list(conditions), notes=notes, created_at=joined,
        ).to_dict())
    saved_patients = repo.add_many(Collection.USERS, patients)
    patient_ids = {p["username"]: p["id"] for p in saved_patients}

    moods, journals = [], []
    for username, *_, pattern in PATIENTS:
        if pattern:
            moods.extend(_moods(patient_ids[username], pattern, today, rng))
        if username in JOURNAL_PATIENTS:
            journals.extend(_journals(patient_ids[username], today, rng))
    repo.add_many(Collection.MOODS, moods)
    repo.add_many(Collection.JOURNALS, journals)

    by_mhwp: Dict[int, List[int]] = {}
    for patient in saved_patients:
        if patient["mhwp_id"] is not None:
            by_mhwp.setdefault(patient["mhwp_id"], []).append(patient["id"])
    repo.add_many(Collection.APPOINTMENTS, _appointments(today, by_mhwp))


def ensure_seed_data(repo) -> bool:
    """Create the demo data if there are no users yet (first run). Returns True if it did."""
    if repo.list(Collection.USERS):
        return False
    create_seed_data(repo)
    return True


def reset(data_dir: Path, today: Optional[date] = None) -> None:
    """--reset: delete data/*.json and create the demo data again."""
    repo = Repository(data_dir)
    repo.clear()
    create_seed_data(repo, today=today)


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def _moods(patient_id: int, pattern: str, today: date, rng: random.Random) -> List[dict]:
    first, last, wobble = MOOD_PATTERNS[pattern]
    entries = []
    for days_ago in range(MOOD_DAYS, 0, -1):          # 30 days ago ... yesterday
        day = today - timedelta(days=days_ago)
        progress = (MOOD_DAYS - days_ago) / (MOOD_DAYS - 1)   # 0.0 -> 1.0
        recent_low = pattern == "falling" and days_ago <= 3
        if not recent_low and rng.random() < SKIP_CHANCE:
            continue
        if recent_low:
            level = rng.choice([1, 2])
        else:
            level = round(first + (last - first) * progress) + rng.randint(-wobble, wobble)
            level = max(MOOD_MIN, min(MOOD_MAX, level))
        comment = ""
        if rng.random() < COMMENT_CHANCE:
            comment = rng.choice(LOW_COMMENTS if level <= 3 else GOOD_COMMENTS)
        logged_at = datetime.combine(day, time(rng.randint(19, 22), rng.randint(0, 59)))
        entries.append(MoodEntry(patient_id=patient_id, date=dates.to_str(day), level=level,
                                 comment=comment, created_at=dates.to_str(logged_at)).to_dict())
    return entries


def _journals(patient_id: int, today: date, rng: random.Random) -> List[dict]:
    days = sorted(rng.sample(range(1, 11), 3), reverse=True)   # 3 days within the last 10, oldest first
    entries = []
    for days_ago in days:
        written = datetime.combine(today - timedelta(days=days_ago),
                                   time(rng.randint(18, 22), rng.randint(0, 59)))
        entries.append(JournalEntry(patient_id=patient_id, timestamp=dates.to_str(written),
                                    text=rng.choice(JOURNAL_TEXTS)).to_dict())
    return entries


def _appointments(today: date, patients_by_mhwp: Dict[int, List[int]]) -> List[dict]:
    """For every MHWP: last week (one confirmed, one cancelled), Monday of this
    week (confirmed, so the admin summary has something to count) and the next
    three working days (one confirmed, two requests waiting for confirmation)."""
    monday = dates.week_start(today)
    last_monday = monday - timedelta(days=7)
    upcoming = _next_working_days(today, 3)
    records = []
    for index, (mhwp_id, patient_ids) in enumerate(sorted(patients_by_mhwp.items())):
        first, last, middle = patient_ids[0], patient_ids[-1], patient_ids[len(patient_ids) // 2]
        plan = [
            # (day, hour, patient, status, cancelled_by, reason)
            (last_monday + timedelta(days=2), 10 + index, first, Status.CONFIRMED, None, ""),
            (last_monday + timedelta(days=3), 15, last, Status.CANCELLED, last,
             "Feeling unwell, will book again."),
            (monday, 9 + index, first, Status.CONFIRMED, None, ""),
            (upcoming[0], 10 + index, first, Status.CONFIRMED, None, ""),
            (upcoming[1], 14, last, Status.REQUESTED, None, ""),
            (upcoming[2], 11, middle, Status.REQUESTED, None, ""),
        ]
        for day, hour, patient_id, status, cancelled_by, reason in plan:
            start = datetime.combine(day, time(hour, 0))
            booked = min(day - timedelta(days=3), today - timedelta(days=1))
            records.append(Appointment(
                patient_id=patient_id, mhwp_id=mhwp_id,
                start=dates.to_str(start),
                end=dates.to_str(start + timedelta(minutes=SLOT_MINUTES)),
                status=status, cancelled_by=cancelled_by, reason=reason,
                created_at=dates.to_str(datetime.combine(booked, time(12, 0))),
            ).to_dict())
    return records


def _next_working_days(after: date, count: int) -> List[date]:
    days = []
    day = after
    while len(days) < count:
        day += timedelta(days=1)
        if day.weekday() in WORK_DAYS:
            days.append(day)
    return days

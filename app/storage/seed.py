"""P1: create fictional demo users with empty passwords. P5 adds their mood history."""

from __future__ import annotations

from datetime import date, timedelta

from app.models.mood import MoodEntry
from app.models.user import Admin, MHWP, Patient
from app.storage.repository import Repository
from app.utils.constants import DATE_FMT

# Thirty daily moods for every allocated patient. patient8 is left blank on purpose.
MOOD_DAYS = 30
MOOD_USERNAMES = (
    "patient1",
    "patient2",
    "patient3",
    "patient4",
    "patient5",
    "patient6",
    "patient7",
)


# username, first name, last name, email, specialisation
MHWPS = [
    ("mhwp1", "Ben", "Jones", "ben.jones@example.com", "Cognitive behavioural therapy"),
    ("mhwp2", "Priya", "Shah", "priya.shah@example.com", "Counselling"),
    ("mhwp3", "Tom", "O'Neill", "tom.oneill@example.com", "Mindfulness-based therapy"),
]


# username, first name, last name, email, emergency contact email, MHWP
PATIENTS = [
    ("patient1", "Alice", "Smith", "alice.smith@example.com", "john.smith@example.com", "mhwp1"),
    ("patient2", "Omar", "Haddad", "omar.haddad@example.com", "leila.haddad@example.com", "mhwp1"),
    ("patient3", "Carl", "Wu", "carl.wu@example.com", "mei.wu@example.com", "mhwp1"),
    ("patient4", "Dana", "Patel", "dana.patel@example.com", "raj.patel@example.com", "mhwp2"),
    ("patient5", "Emma-Rose", "Brown", "emma.brown@example.com", "kate.brown@example.com", "mhwp2"),
    ("patient6", "Chloé", "Martin", "chloe.martin@example.com", "luc.martin@example.com", "mhwp3"),
    ("patient7", "Grace", "Okafor", "grace.okafor@example.com", "ade.okafor@example.com", "mhwp3"),
    ("patient8", "Hugo", "Silva", "hugo.silva@example.com", "ana.silva@example.com", None),
]


def create_demo_data(repo: Repository) -> None:
    """Add demo accounts and mood history without creating audit entries."""

    repo.add(
        "users",
        Admin("admin", "Sam", "Taylor", "admin@example.com").to_dict(),
        audit=False,
    )

    mhwp_ids = {}

    for username, first, last, email, specialisation in MHWPS:
        mhwp = MHWP(username, first, last, email, specialisation)
        mhwp_ids[username] = repo.add("users", mhwp.to_dict(), audit=False)

    for username, first, last, email, emergency, mhwp_name in PATIENTS:
        mhwp_id = None

        if mhwp_name is not None:
            mhwp_id = mhwp_ids[mhwp_name]

        patient = Patient(
            username,
            first,
            last,
            email,
            emergency,
            mhwp_id
        )

        repo.add("users", patient.to_dict(), audit=False)
    seed_moods(repo)


def seed_moods(repo: Repository) -> None:
    """Store 30 consecutive daily moods, ending today, for patient1-patient7.

    Alice (patient1) finishes on three low days so the later alert has something to find.
    Hugo (patient8) has no moods.
    """
    today = date.today()
    start = today - timedelta(days=MOOD_DAYS - 1)
    # One write for the whole history. Saving once per day rewrites the file hundreds of times.
    records = repo.get_all("moods")
    next_id = 1
    for existing in records:
        if existing["id"] >= next_id:
            next_id = existing["id"] + 1
    for username in MOOD_USERNAMES:
        user = repo.get_user_by_username(username)
        if user is None:
            continue
        levels = _mood_levels(username)
        for offset, level in enumerate(levels):
            mood_date = (start + timedelta(days=offset)).strftime(DATE_FMT)
            comment = ""
            if offset == MOOD_DAYS - 1 and username == "patient1":
                comment = "Hard to get going today."
            elif offset == MOOD_DAYS - 1 and username == "patient3":
                comment = "Slept better than last week."
            entry = MoodEntry(user["id"], mood_date, level, comment, mood_id=next_id)
            records.append(entry.to_dict())
            next_id += 1
    repo._save("moods", records, audit=False)


def _mood_levels(username: str) -> list[int]:
    """Thirty levels, oldest first. Only Alice ends on a low streak."""
    if username == "patient1":
        return [6] * 5 + [5] * 5 + [4] * 8 + [3] * 9 + [2] * 3
    base = {
        "patient2": 4,
        "patient3": 5,
        "patient4": 4,
        "patient5": 3,
        "patient6": 5,
        "patient7": 4,
    }[username]
    wobble = (0, 1, 0, 0, 1)
    return [base + wobble[index % 5] for index in range(MOOD_DAYS)]

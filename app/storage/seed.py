
"""P1: create fictional demo users with empty passwords."""

from __future__ import annotations

from app.storage.repository import Repository
from app.models.user import Admin, MHWP, Patient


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
    """Add admin, mhwp1-mhwp3 and patient1-patient8 to an empty repository."""

    repo.add(
        "users",
        Admin("admin", "Sam", "Taylor", "admin@example.com").to_dict()
    )

    mhwp_ids = {}

    for username, first, last, email, specialisation in MHWPS:
        mhwp = MHWP(username, first, last, email, specialisation)
        mhwp_ids[username] = repo.add("users", mhwp.to_dict())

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

        repo.add("users", patient.to_dict())

"""P1: create fictional demo users with empty passwords."""

from __future__ import annotations
from app.storage.repository import Repository

from app.models.user import Admin, MHWP, Patient

from app.models.appointment import Appointment
from datetime import datetime, timedelta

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


# Patient, doctor, appointment start, status
APPOINTMENTS = [
    ("patient1", "mhwp1", "2026-11-23T10:00", "REQUESTED"),
    ("patient2", "mhwp1", "2026-11-23T14:00", "CONFIRMED"),
    ("patient3", "mhwp1", "2026-11-24T11:00", "CANCELLED"),
    ("patient1", "mhwp1", "2026-11-25T15:00", "CONFIRMED"),
    ("patient4", "mhwp2", "2026-11-24T09:00", "REQUESTED"),
    ("patient5", "mhwp2", "2026-11-26T13:00", "CONFIRMED"),
    ("patient6", "mhwp3", "2026-11-25T12:00", "CONFIRMED"),
    ("patient7", "mhwp3", "2026-11-27T16:00", "REQUESTED"),
]



def create_demo_data(repo: Repository) -> None:
    """Add admin, mhwp1-mhwp3 and patient1-patient8 to an empty repository."""
    repo.add("users", Admin("admin", "Sam", "Taylor", "admin@example.com").to_dict())

    mhwp_ids = {}   # username -> id
    for username, first, last, email, specialisation in MHWPS:
        mhwp = MHWP(username, first, last, email, specialisation)
        mhwp_ids[username] = repo.add("users", mhwp.to_dict())

    patient_ids = {}

    for username, first, last, email, emergency, mhwp_name in PATIENTS:
        mhwp_id = None
        if mhwp_name is not None:
            mhwp_id = mhwp_ids[mhwp_name]
        patient = Patient(username, first, last, email, emergency, mhwp_id)
        patient_ids[username] = repo.add("users", patient.to_dict())

    for patient_name, mhwp_name, start, status in APPOINTMENTS:
        start_datetime = datetime.fromisoformat(start)
        end_datetime = start_datetime + timedelta(hours=1)
        
        appointment = Appointment(
            patient_id=patient_ids[patient_name],
            mhwp_id=mhwp_ids[mhwp_name],
            start=start_datetime.isoformat(),
            end=end_datetime.isoformat(),
            status=status
        )
        repo.add("appointments", appointment.to_dict())
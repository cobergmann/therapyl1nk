"""Users: one base class and a subclass per role.

users.json holds all three roles in one list. Each record carries the fields of
its own class (Admin has no emergency_email, for example); user_from_dict()
picks the class from the "role" field.
"""

from dataclasses import dataclass, field
from typing import List, Optional

from app.models.base import Record
from app.utils.constants import Role
from app.utils.errors import DataFileError


@dataclass
class User(Record):
    username: str
    password: str = ""          # plain text; empty for every seeded user (Note 1 of the brief)
    role: str = ""              # Role.ADMIN / Role.MHWP / Role.PATIENT
    first_name: str = ""
    last_name: str = ""
    email: str = ""
    is_disabled: bool = False   # A-d: can still log in, cannot change anything
    created_at: str = ""        # "YYYY-MM-DDTHH:MM:SS"
    id: Optional[int] = None    # given by the Repository; None until saved

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()


@dataclass
class Patient(User):
    role: str = Role.PATIENT
    emergency_email: str = ""
    mhwp_id: Optional[int] = None                        # A-a: one MHWP per patient
    conditions: List[str] = field(default_factory=list)  # M-d: names from constants.CONDITIONS
    notes: List[dict] = field(default_factory=list)      # M-c: {"date", "author", "text"}; append only


@dataclass
class MHWP(User):
    role: str = Role.MHWP
    specialisation: str = ""


@dataclass
class Admin(User):
    role: str = Role.ADMIN


USER_CLASSES = {Role.ADMIN: Admin, Role.MHWP: MHWP, Role.PATIENT: Patient}


def user_from_dict(data: dict) -> User:
    """Return a Patient, MHWP or Admin depending on data["role"].
    The Repository returns dicts; services convert them with this."""
    user_class = USER_CLASSES.get(data.get("role"))
    if user_class is None:
        raise DataFileError(
            f"User {data.get('username', '?')!r} has an unknown role {data.get('role')!r}. "
            "Run 'python main.py --reset' to restore the demo data."
        )
    return user_class.from_dict(data)

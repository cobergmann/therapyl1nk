"""P1: user model fields and conversion interfaces."""

from __future__ import annotations

from app.utils.errors import DataFileError


class User:
    """Shared fields for Admin, MHWP and Patient."""
    ROLE = ''

    def __init__(
        self,
        username: str,
        first_name: str,
        last_name: str,
        email: str,
        password: str = '',
        is_disabled: bool = False,
        user_id: int | None = None,
    ) -> None:
        """Make a user. user_id stays None until the repository saves the user."""
        self.id = user_id
        self.username = username
        self.password = password          # plain text; the brief asks for empty passwords (Note 1)
        self.role = self.ROLE
        self.first_name = first_name
        self.last_name = last_name
        self.email = email
        self.is_disabled = is_disabled    # True if the admin has disabled this user

    def full_name(self) -> str:
        """First and last name, e.g. "Alice Smith"."""
        return self.first_name + " " + self.last_name

    def to_dict(self) -> dict:
        """This user as a dictionary, ready to be saved."""
        return {
            "id": self.id,
            "username": self.username,
            "password": self.password,
            "role": self.role,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "email": self.email,
            "is_disabled": self.is_disabled,
        }

    @classmethod
    def from_dict(cls, data: dict) -> User:
        """Make a user from a dictionary saved with to_dict()."""
        return cls(data["username"], data["first_name"], data["last_name"], data["email"],
                   password=data["password"], is_disabled=data["is_disabled"],
                   user_id=data["id"])


class Admin(User):
    """Administrator account."""
    ROLE = 'admin'


class MHWP(User):
    """A mental health and wellbeing practitioner."""
    ROLE = 'mhwp'

    def __init__(
        self,
        username: str,
        first_name: str,
        last_name: str,
        email: str,
        specialisation: str = '',
        password: str = '',
        is_disabled: bool = False,
        user_id: int | None = None,
    ) -> None:
        """Make an MHWP: a User plus a specialisation."""
        User.__init__(self, username, first_name, last_name, email,
                      password, is_disabled, user_id)
        self.specialisation = specialisation

    def to_dict(self) -> dict:
        """User.to_dict() plus the specialisation."""
        data = User.to_dict(self)
        data["specialisation"] = self.specialisation
        return data

    @classmethod
    def from_dict(cls, data: dict) -> MHWP:
        """Make an MHWP from a dictionary saved with to_dict()."""
        return cls(data["username"], data["first_name"], data["last_name"], data["email"],
                   specialisation=data["specialisation"], password=data["password"],
                   is_disabled=data["is_disabled"], user_id=data["id"])


class Patient(User):
    """A patient. Each patient has at most one MHWP."""
    ROLE = 'patient'

    def __init__(
        self,
        username: str,
        first_name: str,
        last_name: str,
        email: str,
        emergency_email: str = '',
        mhwp_id: int | None = None,
        conditions: list[str] | None = None,
        notes: list[dict] | None = None,
        password: str = '',
        is_disabled: bool = False,
        user_id: int | None = None,
    ) -> None:
        """Make a patient: a User plus the patient's own fields."""
        User.__init__(self, username, first_name, last_name, email,
                      password, is_disabled, user_id)
        self.emergency_email = emergency_email
        self.mhwp_id = mhwp_id            # id of this patient's MHWP, or None
        # Keep default lists separate for each patient.
        if conditions is None:
            conditions = []
        if notes is None:
            notes = []
        self.conditions = conditions      # list of condition names
        self.notes = notes                # list of notes about the patient

    def to_dict(self) -> dict:
        """User.to_dict() plus the patient's own fields."""
        data = User.to_dict(self)
        data["emergency_email"] = self.emergency_email
        data["mhwp_id"] = self.mhwp_id
        data["conditions"] = self.conditions
        data["notes"] = self.notes
        return data

    @classmethod
    def from_dict(cls, data: dict) -> Patient:
        """Make a patient from a dictionary saved with to_dict()."""
        return cls(data["username"], data["first_name"], data["last_name"], data["email"],
                   emergency_email=data["emergency_email"], mhwp_id=data["mhwp_id"],
                   conditions=data["conditions"], notes=data["notes"],
                   password=data["password"], is_disabled=data["is_disabled"],
                   user_id=data["id"])


def user_from_dict(data: dict) -> User:
    """Turn a saved dictionary into an Admin, MHWP or Patient, depending on its role."""
    required_text = ("username", "password", "role", "first_name", "last_name", "email")
    if (type(data) != dict
            or any(type(data.get(field)) != str for field in required_text)
            or type(data.get("is_disabled")) != bool
            or "id" not in data
            or (data["id"] is not None and type(data["id"]) != int)):
        raise DataFileError("A saved user record has missing or invalid fields.")
    if data["role"] == Patient.ROLE:
        if (type(data.get("emergency_email")) != str
                or "mhwp_id" not in data
                or (data["mhwp_id"] is not None and type(data["mhwp_id"]) != int)
                or type(data.get("conditions")) != list
                or any(type(condition) != str for condition in data["conditions"])
                or type(data.get("notes")) != list
                or any(type(note) != dict for note in data["notes"])):
            raise DataFileError("A saved patient record has missing or invalid fields.")
    if data["role"] == MHWP.ROLE and type(data.get("specialisation")) != str:
        raise DataFileError("A saved MHWP record has no valid specialisation.")
    if data["role"] == Admin.ROLE:
        return Admin.from_dict(data)
    if data["role"] == MHWP.ROLE:
        return MHWP.from_dict(data)
    if data["role"] == Patient.ROLE:
        return Patient.from_dict(data)
    raise DataFileError("User " + data["username"] + " has an unknown role.")

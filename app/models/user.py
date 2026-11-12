"""P1 skeleton: user model fields and conversion interfaces."""

from __future__ import annotations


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
        raise NotImplementedError

    def to_dict(self) -> dict:
        """This user as a dictionary, ready to be saved."""
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data: dict) -> User:
        """Make a user from a dictionary saved with to_dict()."""
        raise NotImplementedError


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
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data: dict) -> MHWP:
        """Make an MHWP from a dictionary saved with to_dict()."""
        raise NotImplementedError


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
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data: dict) -> Patient:
        """Make a patient from a dictionary saved with to_dict()."""
        raise NotImplementedError


def user_from_dict(data: dict) -> User:
    """Turn a saved dictionary into an Admin, MHWP or Patient, depending on its role."""
    raise NotImplementedError

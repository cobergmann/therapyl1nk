"""P1 skeleton: user model fields and conversion interfaces."""


class User:
    """Shared fields for Admin, MHWP and Patient."""
    ROLE = ''

    def __init__(self, username, first_name, last_name, email, password='', is_disabled=False, user_id=None):
        """Make a user. user_id stays None until the repository saves the user."""
        raise NotImplementedError

    def full_name(self):
        """First and last name, e.g. "Alice Smith"."""
        raise NotImplementedError

    def to_dict(self):
        """This user as a dictionary, ready to be saved."""
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data):
        """Make a user from a dictionary saved with to_dict()."""
        raise NotImplementedError


class Admin(User):
    """Administrator account."""
    ROLE = 'admin'


class MHWP(User):
    """A mental health and wellbeing practitioner."""
    ROLE = 'mhwp'

    def __init__(self, username, first_name, last_name, email, specialisation='', password='', is_disabled=False, user_id=None):
        """Make an MHWP: a User plus a specialisation."""
        raise NotImplementedError

    def to_dict(self):
        """User.to_dict() plus the specialisation."""
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data):
        """Make an MHWP from a dictionary saved with to_dict()."""
        raise NotImplementedError


class Patient(User):
    """A patient. Each patient has at most one MHWP."""
    ROLE = 'patient'

    def __init__(self, username, first_name, last_name, email, emergency_email='', mhwp_id=None, conditions=None, notes=None, password='', is_disabled=False, user_id=None):
        """Make a patient: a User plus the patient's own fields."""
        raise NotImplementedError

    def to_dict(self):
        """User.to_dict() plus the patient's own fields."""
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data):
        """Make a patient from a dictionary saved with to_dict()."""
        raise NotImplementedError


def user_from_dict(data):
    """Turn a saved dictionary into an Admin, MHWP or Patient, depending on its role."""
    raise NotImplementedError

"""P1 skeleton: appointment model fields and conversion interfaces."""


class Appointment:
    """An appointment between a patient and an MHWP."""
    REQUESTED = 'REQUESTED'
    CONFIRMED = 'CONFIRMED'
    CANCELLED = 'CANCELLED'

    def __init__(self, patient_id, mhwp_id, start, end, status='REQUESTED', cancelled_by=None, reason='', appointment_id=None):
        """Make an appointment. appointment_id stays None until the repository saves it."""
        raise NotImplementedError

    def to_dict(self):
        """This appointment as a dictionary, ready to be saved."""
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data):
        """Make an appointment from a dictionary saved with to_dict()."""
        raise NotImplementedError

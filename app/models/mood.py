"""P1 skeleton: mood model fields and conversion interfaces."""


class MoodEntry:
    """A patient's mood on one day."""

    def __init__(self, patient_id, date, level, comment='', mood_id=None):
        """Make a mood entry. mood_id stays None until the repository saves it."""
        raise NotImplementedError

    def to_dict(self):
        """This mood entry as a dictionary, ready to be saved."""
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data):
        """Make a mood entry from a dictionary saved with to_dict()."""
        raise NotImplementedError

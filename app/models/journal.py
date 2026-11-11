"""P1 skeleton: journal model fields and conversion interfaces."""


class JournalEntry:
    """One entry in a patient's journal."""

    def __init__(self, patient_id, timestamp, text, entry_id=None):
        """Make a journal entry. entry_id stays None until the repository saves it."""
        raise NotImplementedError

    def to_dict(self):
        """This journal entry as a dictionary, ready to be saved."""
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data):
        """Make a journal entry from a dictionary saved with to_dict()."""
        raise NotImplementedError

"""Behaviour shared by every dataclass that the Repository stores."""

import copy
from dataclasses import asdict, fields

from app.utils.errors import DataFileError


class Record:
    """Mixin for stored dataclasses: to_dict() for saving, from_dict() for loading.

    from_dict() ignores keys the class does not know (a field that was removed,
    or another role's field) and uses the default for keys that are missing, so
    a record written by an older version of the code still loads.

    Every stored dataclass ends with `id: Optional[int] = None`: the Repository
    gives out ids, so a new object has no id until it has been saved.
    """

    def to_dict(self) -> dict:
        """A plain dict (a deep copy) that the Repository can save as JSON."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict):
        """Build the object from a dict that came from the Repository."""
        known = {f.name for f in fields(cls)}
        values = {key: copy.deepcopy(value) for key, value in data.items() if key in known}
        try:
            return cls(**values)
        except TypeError as error:
            raise DataFileError(
                f"A saved {cls.__name__} record is missing required fields. "
                "Run 'python main.py --reset' to restore the demo data."
            ) from error

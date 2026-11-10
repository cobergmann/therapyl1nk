"""JSON storage (P1): the only code that reads or writes data/*.json (see schema.md).

Each collection is one file, data/<collection>.json:

    {"next_id": 13, "items": [{"id": 1, ...}, {"id": 2, ...}]}

The Repository takes and returns plain dicts; services turn them into
dataclasses. add() gives out the ids, and next_id only goes up, so an id is
never reused. Nothing is kept in memory: every call reads the file, and every
change is saved straight away.
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Optional

from app.utils.constants import Collection, Role
from app.utils.errors import DataFileError, NotFound


class Repository:
    """Load and save the application's records as JSON files in data_dir."""

    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Generic operations: they take and return plain dicts.
    # ------------------------------------------------------------------
    def list(self, collection: str) -> List[dict]:
        """Every record in the collection, in the order they were added."""
        return self._load(collection)["items"]

    def get(self, collection: str, item_id: int) -> Optional[dict]:
        """The record with this id, or None."""
        for item in self._load(collection)["items"]:
            if item["id"] == item_id:
                return item
        return None

    def find(self, collection: str, **conditions) -> List[dict]:
        """Records whose fields equal all the given values, in insertion order.
        Example: repo.find("moods", patient_id=3, date="2026-11-09")"""
        return [item for item in self._load(collection)["items"]
                if _matches(item, conditions)]

    def find_one(self, collection: str, **conditions) -> Optional[dict]:
        """The first record that matches, or None."""
        matches = self.find(collection, **conditions)
        return matches[0] if matches else None

    def add(self, collection: str, item: dict) -> dict:
        """Give the record a new id, save it, and return the saved record.
        Any "id" already in item is ignored: only the Repository gives out ids."""
        return self.add_many(collection, [item])[0]

    def add_many(self, collection: str, items: List[dict]) -> List[dict]:
        """add() for several records with a single write (used by the seed data)."""
        data = self._load(collection)
        saved = []
        for item in items:
            record = _with_id(data["next_id"], item)
            data["items"].append(record)
            data["next_id"] += 1
            saved.append(record)
        self._save(collection, data)
        return saved

    def update(self, collection: str, item: dict) -> dict:
        """Replace the record that has item["id"] and save. Returns the saved record.
        Raises NotFound if there is no such record."""
        data = self._load(collection)
        for index, existing in enumerate(data["items"]):
            if existing["id"] == item.get("id"):
                data["items"][index] = _with_id(existing["id"], item)
                self._save(collection, data)
                return data["items"][index]
        raise NotFound("That record no longer exists. It may have been deleted.")

    def delete(self, collection: str, item_id: int) -> None:
        """Remove one record and save. Raises NotFound if there is no such record."""
        if self.delete_where(collection, id=item_id) == 0:
            raise NotFound("That record no longer exists. It may have been deleted.")

    def delete_where(self, collection: str, **conditions) -> int:
        """Remove every record that matches (same rule as find) and return how many.
        At least one condition is required, so this can never empty a collection by accident."""
        if not conditions:
            raise ValueError("delete_where() needs at least one condition")
        data = self._load(collection)
        kept = [item for item in data["items"] if not _matches(item, conditions)]
        removed = len(data["items"]) - len(kept)
        if removed:
            data["items"] = kept
            self._save(collection, data)
        return removed

    # ------------------------------------------------------------------
    # Special operations
    # ------------------------------------------------------------------
    def get_user_by_username(self, username: str) -> Optional[dict]:
        """The user with this username, ignoring case and surrounding spaces, or None."""
        wanted = username.strip().lower()
        for user in self._load(Collection.USERS)["items"]:
            if str(user.get("username", "")).lower() == wanted:
                return user
        return None

    def delete_user_cascade(self, user_id: int) -> Dict[str, int]:
        """A-c: delete a user together with everything that belongs to them.

        Patient: their appointments, mood entries and journal entries.
        MHWP: their appointments; their patients become unallocated (mhwp_id None).
        The user record itself goes last, so if anything fails half way the user
        still exists and the admin can simply try again.
        Returns how many records were affected, for the confirmation message.
        (If an extra feature adds a collection that refers to users, add it here.)
        """
        user = self.get(Collection.USERS, user_id)
        if user is None:
            raise NotFound("That user no longer exists.")
        counts = {"appointments": 0, "moods": 0, "journals": 0, "patients_unallocated": 0}
        if user.get("role") == Role.PATIENT:
            counts["appointments"] = self.delete_where(Collection.APPOINTMENTS, patient_id=user_id)
            counts["moods"] = self.delete_where(Collection.MOODS, patient_id=user_id)
            counts["journals"] = self.delete_where(Collection.JOURNALS, patient_id=user_id)
        elif user.get("role") == Role.MHWP:
            counts["appointments"] = self.delete_where(Collection.APPOINTMENTS, mhwp_id=user_id)
            counts["patients_unallocated"] = self._unallocate_patients(user_id)
        self.delete(Collection.USERS, user_id)
        return counts

    def clear(self) -> None:
        """Delete every collection file (used by --reset). Logs and the outbox stay."""
        for collection in Collection.ALL:
            path = self._path(collection)
            if path.exists():
                path.unlink()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _load(self, collection: str) -> dict:
        """Read one collection file. A missing file is an empty collection."""
        self._check_collection(collection)
        path = self._path(collection)
        if not path.exists():
            return {"next_id": 1, "items": []}
        try:
            with open(path, encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, ValueError) as error:   # unreadable file, or not valid JSON
            raise DataFileError(_damaged_message(path.name)) from error
        if not isinstance(data, dict) or "items" not in data or "next_id" not in data:
            raise DataFileError(_damaged_message(path.name))
        return data

    def _save(self, collection: str, data: dict) -> None:
        """Write the whole file: first to a temporary file, then swap it in with
        os.replace(), so a crash half way through cannot leave a broken file."""
        path = self._path(collection)
        temp = path.with_name(path.name + ".tmp")
        try:
            with open(temp, "w", encoding="utf-8") as file:
                json.dump(data, file, ensure_ascii=False, indent=2)
            os.replace(temp, path)
        except OSError as error:
            raise DataFileError(f"Could not save {path.name}. "
                                "Check that the data folder is writable.") from error

    def _unallocate_patients(self, mhwp_id: int) -> int:
        data = self._load(Collection.USERS)
        count = 0
        for user in data["items"]:
            if user.get("role") == Role.PATIENT and user.get("mhwp_id") == mhwp_id:
                user["mhwp_id"] = None
                count += 1
        if count:
            self._save(Collection.USERS, data)
        return count

    @staticmethod
    def _check_collection(collection: str) -> None:
        """A typo such as "mood" must fail loudly, not quietly return nothing."""
        if collection not in Collection.ALL:
            raise ValueError(f"Unknown collection {collection!r}. "
                             f"Use one of: {', '.join(Collection.ALL)}")

    def _path(self, collection: str) -> Path:
        return self.data_dir / f"{collection}.json"


def _matches(item: dict, conditions: dict) -> bool:
    return all(item.get(key) == value for key, value in conditions.items())


def _with_id(item_id: int, item: dict) -> dict:
    """A copy of item with the given id, placed first so the file is easy to read."""
    record = {"id": item_id}
    record.update({key: value for key, value in item.items() if key != "id"})
    return record


def _damaged_message(file_name: str) -> str:
    return (f"The data file {file_name} is damaged and cannot be read. "
            "Run 'python main.py --reset' to restore the demo data "
            "(this removes any changes saved since).")

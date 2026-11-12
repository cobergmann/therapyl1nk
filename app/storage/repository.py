"""P1 skeleton: JSON storage for lists of record dictionaries."""

from __future__ import annotations
from pathlib import Path

COLLECTIONS = ["users", "appointments", "moods", "journals", "email_log"]


class Repository:
    """Manage the application's records in a data folder."""

    def __init__(self, data_folder: str | Path) -> None:
        """Use the files in data_folder. The folder is created if it does not exist."""
        raise NotImplementedError

    def get_all(self, collection: str) -> list[dict]:
        """Every record in the collection (a list of dictionaries), in the order they were added."""
        raise NotImplementedError

    def get(self, collection: str, record_id: int) -> dict | None:
        """The record with this id, or None if there is none."""
        raise NotImplementedError

    def find(self, collection: str, **conditions: object) -> list[dict]:
        """Every record whose fields have the given values, for example: repo.find("moods", patient_id=3, date="2026-11-09")"""
        raise NotImplementedError

    def add(self, collection: str, record: dict) -> int:
        """Give the record a new id (one more than the biggest id so far), save it, and return the new id."""
        raise NotImplementedError

    def update(self, collection: str, record: dict) -> None:
        """Replace the saved record that has the same id as record, and save."""
        raise NotImplementedError

    def delete(self, collection: str, record_id: int) -> None:
        """Remove the record with this id, and save."""
        raise NotImplementedError

    def get_user_by_username(self, username: str) -> dict | None:
        """The user record with this username (capital letters and spaces around it do not matter), or None."""
        raise NotImplementedError

    def delete_user_and_records(self, user_id: int) -> None:
        """Delete a user and their records. For a patient: their appointments, moods and journals. For an MHWP: their appointments, and their patients get mhwp_id None."""
        raise NotImplementedError

    def delete_all(self) -> None:
        """Delete every data file (used by --reset)."""
        raise NotImplementedError

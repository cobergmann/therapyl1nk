"""P1: JSON storage for lists of record dictionaries."""

from __future__ import annotations
from pathlib import Path

import json
import os

from app.utils.errors import DataFileError, NotFound

# The kinds of records we keep. Each one is a file: data/<name>.json
COLLECTIONS = ["users", "appointments", "moods", "journals", "assessments", "email_log", "safety_plans"]


class Repository:
    """Manage the application's records in a data folder."""

    def __init__(self, data_folder: str | Path) -> None:
        """Use the files in data_folder. The folder is created if it does not exist."""
        self.data_folder = data_folder
        try:
            os.makedirs(data_folder, exist_ok=True)
        except OSError as error:
            raise DataFileError("Could not create or access the data folder.") from error

    def get_all(self, collection: str) -> list[dict]:
        """Every record in the collection (a list of dictionaries), in the order they were added."""
        path = self._path(collection)
        try:
            with open(path, "r", encoding="utf-8") as file:
                records = json.load(file)
        except FileNotFoundError:
            return []
        except ValueError:
            records = None
        except OSError as error:
            raise DataFileError("Could not read " + collection + ".json. "
                                "Check the file and folder permissions.") from error
        damaged = ("The data file " + collection + ".json is damaged. "
                   "Run 'python main.py --reset' to restore the demo data.")
        if type(records) != list:
            raise DataFileError(damaged)
        seen_ids = set()
        for record in records:
            if (type(record) != dict or type(record.get("id")) != int
                    or record["id"] < 1 or record["id"] in seen_ids):
                raise DataFileError(damaged)
            seen_ids.add(record["id"])
        return records

    def get(self, collection: str, record_id: int) -> dict | None:
        """The record with this id, or None if there is none."""
        for record in self.get_all(collection):
            if record["id"] == record_id:
                return record
        return None

    def find(self, collection: str, **conditions: object) -> list[dict]:
        """Every record whose fields have the given values, for example: repo.find("moods", patient_id=3, date="2026-11-09")"""
        matches = []
        for record in self.get_all(collection):
            if _matches(record, conditions):
                matches.append(record)
        return matches

    def add(self, collection: str, record: dict) -> int:
        """Give the record a new id (one more than the biggest id so far), save it, and return the new id."""
        records = self.get_all(collection)
        new_id = 1
        for existing in records:
            if existing["id"] >= new_id:
                new_id = existing["id"] + 1
        record["id"] = new_id
        records.append(record)
        self._save(collection, records)
        return new_id

    def update(self, collection: str, record: dict) -> None:
        """Replace the saved record that has the same id as record, and save."""
        records = self.get_all(collection)
        for i in range(len(records)):
            if records[i]["id"] == record["id"]:
                records[i] = record
                self._save(collection, records)
                return
        raise NotFound("That record no longer exists.")

    def delete(self, collection: str, record_id: int) -> None:
        """Remove the record with this id, and save."""
        records = self.get_all(collection)
        kept = [record for record in records if record["id"] != record_id]
        if len(kept) == len(records):
            raise NotFound("That record no longer exists.")
        self._save(collection, kept)

    def get_user_by_username(self, username: str) -> dict | None:
        """The user record with this username (capital letters and spaces around it do not matter), or None."""
        wanted = username.strip().lower()
        for user in self.get_all("users"):
            if type(user.get("username")) != str:
                raise DataFileError("A saved user record has no valid username.")
            if user["username"].lower() == wanted:
                return user
        return None

    def delete_user_and_records(self, user_id: int) -> None:
        """Delete a user and their records. For a patient: their appointments, moods, journals and assessments. For an MHWP: their appointments, and their patients get mhwp_id None."""
        user = self.get("users", user_id)
        if user is None:
            raise NotFound("That user no longer exists.")
        if user["role"] == "patient":
            for collection in ["appointments", "moods", "journals", "assessments", "safety_plans"]:
                kept = [r for r in self.get_all(collection) if r["patient_id"] != user_id]
                self._save(collection, kept)
        elif user["role"] == "mhwp":
            kept = [r for r in self.get_all("appointments") if r["mhwp_id"] != user_id]
            self._save("appointments", kept)
            for patient in self.find("users", role="patient", mhwp_id=user_id):
                patient["mhwp_id"] = None
                self.update("users", patient)
        self.delete("users", user_id)

    def delete_all(self) -> None:
        """Delete every data file (used by --reset)."""
        for collection in COLLECTIONS:
            path = self._path(collection)
            try:
                os.remove(path)
            except FileNotFoundError:
                continue
            except OSError as error:
                raise DataFileError("Could not delete " + collection + ".json.") from error

    def _save(self, collection: str, records: list[dict]) -> None:
        """Write a temporary file, then replace the original after a successful write."""
        path = self._path(collection)
        temporary_path = path + ".tmp"
        try:
            with open(temporary_path, "w", encoding="utf-8") as file:
                json.dump(records, file, indent=2)
            os.replace(temporary_path, path)
        except (OSError, TypeError, ValueError) as error:
            raise DataFileError("Could not save " + collection + ".json. "
                                "The existing data was kept.") from error
        finally:
            try:
                if os.path.exists(temporary_path):
                    os.remove(temporary_path)
            except OSError:
                pass

    def _path(self, collection: str) -> str:
        """The file of a collection, e.g. data/moods.json. Unknown names are refused."""
        if collection not in COLLECTIONS:
            raise ValueError("Unknown collection: " + collection)
        return os.path.join(self.data_folder, collection + ".json")


def _matches(record: dict, conditions: dict) -> bool:
    """True if the record has every field=value in conditions."""
    for field in conditions:
        if field not in record or record[field] != conditions[field]:
            return False
    return True

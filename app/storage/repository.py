"""P1: JSON storage for lists of record dictionaries."""

from __future__ import annotations
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import uuid4

import json
import os

from app.storage.audit import (
    AUDIT_LOG,
    audit_entry,
    deleted_account_username,
    describe_change,
    user_label,
)
from app.utils.errors import AlreadyExists, DataFileError, NotFound, PermissionDenied

if TYPE_CHECKING:
    from app.models.user import User

# The kinds of records we keep. Each one is a file: data/<name>.json
COLLECTIONS = [
    "users", "appointments", "moods", "journals", "assessments", "email_log", "safety_plans",
    "waiting_list", AUDIT_LOG
]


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
        if collection == AUDIT_LOG:
            damaged = "The audit log is damaged. Restore audit_log.json from a backup."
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

    def add(
        self, collection: str, record: dict, *, actor: User | None = None, audit: bool = True
    ) -> int:
        """Give the record a new id (one more than the biggest id so far), save it, and return the new id."""
        records = self.get_all(collection)
        if collection == "users":
            _require_available_email(record.get("email"), records)
        new_id = 1
        for existing in records:
            if existing["id"] >= new_id:
                new_id = existing["id"] + 1
        record["id"] = new_id
        records.append(record)
        self._save(collection, records, actor=actor, audit=audit)
        return new_id

    def update(self, collection: str, record: dict, *, actor: User | None = None) -> None:
        """Replace the saved record that has the same id as record, and save."""
        records = self.get_all(collection)
        for i in range(len(records)):
            if records[i]["id"] == record["id"]:
                if collection == "users":
                    _require_available_email(
                        record.get("email"), records, user_id=record["id"]
                    )
                records[i] = record
                self._save(collection, records, actor=actor)
                return
        raise NotFound("That record no longer exists.")

    def delete(self, collection: str, record_id: int, *, actor: User | None = None) -> None:
        """Remove the record with this id, and save."""
        records = self.get_all(collection)
        kept = [record for record in records if record["id"] != record_id]
        if len(kept) == len(records):
            raise NotFound("That record no longer exists.")
        self._save(collection, kept, actor=actor)

    def get_user_by_username(self, username: str) -> dict | None:
        """The user record with this username (capital letters and spaces around it do not matter), or None."""
        wanted = username.strip().lower()
        for user in self.get_all("users"):
            if type(user.get("username")) != str:
                raise DataFileError("A saved user record has no valid username.")
            if user["username"].lower() == wanted:
                return user
        return None

    def require_available_email(self, email: str, *, user_id: int | None = None) -> None:
        """Raise if an account email is taken, allowing a user to keep their own."""
        _require_available_email(email, self.get_all("users"), user_id=user_id)

    def used_usernames(self) -> set[str]:
        """Return usernames in use or retained in the account deletion history."""
        usernames = set()
        for user in self.get_all("users"):
            username = user.get("username")
            if not isinstance(username, str):
                raise DataFileError("A saved user record has no valid username.")
            usernames.add(username.strip().lower())
        for entry in self.find(AUDIT_LOG, operation="delete"):
            if entry.get("collection") != "users":
                continue
            username = deleted_account_username(entry)
            if username:
                usernames.add(username.strip().lower())
        return usernames

    def delete_user_and_records(self, user_id: int, *, actor: User | None = None) -> None:
        """Delete a user and their records, and unassign their patients if they are an MHWP."""
        user = self.get("users", user_id)
        if user is None:
            raise NotFound("That user no longer exists.")
        cascade_id = uuid4().hex
        if user["role"] == "patient":
            for collection in ["appointments", "moods", "journals", "assessments", "safety_plans", "waiting_list"]:
                kept = [r for r in self.get_all(collection) if r["patient_id"] != user_id]
                self._save(collection, kept, actor=actor, cascade_id=cascade_id)
        elif user["role"] == "mhwp":
            for collection in ["appointments", "waiting_list"]:
                kept = [r for r in self.get_all(collection) if r["mhwp_id"] != user_id]
                self._save(collection, kept, actor=actor, cascade_id=cascade_id)

        users = self.get_all("users")
        if user["role"] == "mhwp":
            for patient in users:
                if patient.get("role") == "patient" and patient.get("mhwp_id") == user_id:
                    patient["mhwp_id"] = None
        kept_users = [record for record in users if record["id"] != user_id]
        self._save("users", kept_users, actor=actor, cascade_id=cascade_id)

    def delete_all(self) -> None:
        """Remove all saved collections, including the audit log."""
        for collection in COLLECTIONS:
            self._remove_file(collection)

    def _remove_file(self, collection: str) -> None:
        try:
            os.remove(self._path(collection))
        except FileNotFoundError:
            pass
        except OSError as error:
            raise DataFileError(f"Could not delete {collection}.json.") from error

    def _save(
        self,
        collection: str,
        records: list[dict],
        *,
        actor: User | None = None,
        audit: bool = True,
        cascade_id: str | None = None,
    ) -> None:
        """Save changed records and audit them, including bulk changes."""
        if collection == AUDIT_LOG:
            raise PermissionDenied("Audit entries are append-only.")
        if not audit:
            self._write(collection, records)
            return

        had_file = os.path.exists(self._path(collection))
        previous = self.get_all(collection)
        before = {record["id"]: record for record in previous}
        after = {record["id"]: record for record in records}
        changed_ids = [
            record_id for record_id in dict.fromkeys([*before, *after])
            if before.get(record_id) != after.get(record_id)
        ]
        if not changed_ids:
            return

        user_records = records if collection == "users" else self.get_all("users")
        users = {record["id"]: user_label(record) for record in user_records}
        actor_label = f"{actor.full_name()} ({actor.username})" if actor is not None else "System"
        entries = []
        for record_id in changed_ids:
            operation, description = describe_change(
                collection, before.get(record_id), after.get(record_id), users
            )
            entry = audit_entry(actor_label, operation, collection, record_id, description)
            if cascade_id is not None:
                entry["cascade_id"] = cascade_id
            if collection == "users" and operation == "delete":
                entry["username"] = before[record_id].get("username")
            entries.append(entry)

        audit_log = self.get_all(AUDIT_LOG)
        self._write(collection, records)
        try:
            self._append_audit(entries, audit_log)
        except DataFileError as error:
            try:
                if had_file:
                    self._write(collection, previous)
                else:
                    self._remove_file(collection)
            except DataFileError as rollback_error:
                raise DataFileError(
                    f"The audit log could not be saved and {collection}.json could not be restored."
                ) from rollback_error
            raise DataFileError(
                "The audit log could not be saved. The existing data was kept."
            ) from error

    def _append_audit(self, entries: list[dict], log: list[dict]) -> None:
        next_id = max((entry["id"] for entry in log), default=0) + 1
        for entry in entries:
            entry["id"] = next_id
            next_id += 1
        self._write(AUDIT_LOG, log + entries)

    def _write(self, collection: str, records: list[dict]) -> None:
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


def _email_key(value: object) -> str:
    """Normalise saved account emails for comparison."""
    return value.strip().lower() if isinstance(value, str) else ""


def _require_available_email(
    email: object, users: list[dict], *, user_id: int | None = None
) -> None:
    wanted = _email_key(email)
    if not wanted:
        return
    owners = [user["id"] for user in users if _email_key(user.get("email")) == wanted]
    if owners and user_id not in owners:
        raise AlreadyExists("This email address is already used by another account.")

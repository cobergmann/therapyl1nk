"""Describe saved changes without copying the contents of sensitive records."""

from __future__ import annotations

from collections import Counter, defaultdict

from app.utils.dates import now_str


AUDIT_LOG = "audit_log"
DELETED_ACCOUNT_PREFIX = "Deleted account for "

RECORD_NAMES = {
    "appointments": "appointment",
    "assessments": "assessment",
    "email_log": "email log entry",
    "journals": "journal entry",
    "moods": "mood entry",
    "safety_plans": "safety plan",
    "waiting_list": "waiting list entry",
}

FIELD_NAMES = {
    "is_disabled": "account status",
    "mhwp_id": "MHWP assignment",
    "patient_id": "patient",
}


def user_label(record: dict) -> str:
    """Keep the name and username as they were at the time of the change."""
    name = " ".join(
        record[key] for key in ("first_name", "last_name")
        if isinstance(record.get(key), str)
    ).strip()
    username = record.get("username")
    if isinstance(username, str) and username:
        return f"{name} ({username})" if name else username
    return name or f"User #{record['id']}"


def audit_entry(
    actor: str, operation: str, collection: str, record_id: int, description: str
) -> dict:
    return {
        "timestamp": now_str(),
        "actor": actor,
        "operation": operation,
        "collection": collection,
        "record_id": record_id,
        "description": description,
    }


def deleted_account_username(entry: dict) -> str:
    """Read the username from a user-deletion audit entry."""
    username = entry.get("username")
    if isinstance(username, str):
        return username

    # Earlier entries recorded the username only in the account label.
    description = entry.get("description")
    if not isinstance(description, str) or not description.startswith(DELETED_ACCOUNT_PREFIX):
        return ""
    label = description.removeprefix(DELETED_ACCOUNT_PREFIX)
    if label.endswith(")") and " (" in label:
        return label.rsplit(" (", 1)[1][:-1]
    return label


def summarise_account_deletions(entries: list[dict]) -> list[dict]:
    """Show completed account deletions on one line in the audit menu."""
    completed = {}
    related = defaultdict(Counter)
    for entry in entries:
        group = entry.get("cascade_id")
        if not group:
            continue
        collection = entry["collection"]
        if collection == "users" and entry["operation"] == "delete":
            completed[group] = entry["id"]
        else:
            label = "allocations cleared" if collection == "users" else collection.replace("_", " ")
            related[group][label] += 1

    visible = []
    for entry in entries:
        group = entry.get("cascade_id")
        if group in completed:
            if entry["id"] != completed[group]:
                continue
            if group in related:
                counts = ", ".join(f"{label} {count}" for label, count in related[group].items())
                entry = {**entry, "description": f"{entry['description']} (related changes: {counts})"}
        visible.append(entry)
    return visible


def describe_change(
    collection: str,
    before: dict | None,
    after: dict | None,
    users: dict[int, str],
) -> tuple[str, str]:
    """Return the operation and a description suitable for the administrator."""
    record = after if after is not None else before
    fields = set()
    if before is not None and after is not None:
        fields = {
            key for key in before.keys() | after.keys()
            if key not in before or key not in after or before[key] != after[key]
        }

    if collection == "users":
        target = user_label(record)
        if before is None:
            return "add", f"Created account for {target}"
        if after is None:
            return "delete", DELETED_ACCOUNT_PREFIX + target
        if fields == {"mhwp_id"}:
            mhwp_id = record.get("mhwp_id")
            if mhwp_id is None:
                return "update", f"Removed MHWP assignment for {target}"
            if type(mhwp_id) is int:
                mhwp = users.get(mhwp_id, f"User #{mhwp_id}")
                return "update", f"Assigned {target} to {mhwp}"
        if fields == {"is_disabled"} and type(record.get("is_disabled")) is bool:
            verb = "Disabled" if record["is_disabled"] else "Enabled"
            return "update", f"{verb} account for {target}"
        labels = ", ".join(
            FIELD_NAMES.get(key, key.replace("_", " ")) for key in sorted(fields)
        )
        return "update", f"Updated {labels} for {target}"

    target = f"{RECORD_NAMES.get(collection, collection)} #{record['id']}"
    patient_id = record.get("patient_id")
    if type(patient_id) is int:
        patient = users.get(patient_id, f"User #{patient_id}")
        target += f" for {patient}"

    if before is None:
        return "add", f"Added {target}"
    if after is None:
        return "delete", f"Deleted {target}"
    if collection == "appointments" and "status" in fields:
        status = record.get("status")
        if status == "CONFIRMED":
            return "update", f"Confirmed {target}"
        if status == "CANCELLED":
            return "update", f"Cancelled {target}"
    return "update", f"Updated {target}"

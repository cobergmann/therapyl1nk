"""Admin menu. P2 owns allocate, edit, disable and delete."""

from __future__ import annotations

from datetime import datetime

from app.utils import errors
from typing import TYPE_CHECKING

from app.cli.prompts import (
    menu_loop,
    ask_choice,
    ok,
    ask_yes_no,
    print_menu,
    warn,
    ask_name,
    ask_email,
    info,
    ask_conditions,
    ask_specialisation,
)

from app.storage.audit import summarise_account_deletions
from app.utils.constants import MAX_LEN_SPECIALISATION
from app.utils.dates import human

from app.cli import statistics_menu

if TYPE_CHECKING:  # needed to prevent circular imports
    from app.cli.app import Services


def run(s: Services) -> None:
    action_menu = {
        1: ("Allocate a patient to an MHWP", allocate_action),
        2: ("Edit a user", edit_user_action),
        3: ("Disable / enable a user", set_disabled_action),
        4: ("Delete a user", delete_action),
        5: ("Service statistics", statistics_menu.run),
        6: ("Audit log", audit_log_action),
        0: ("Log out", None),
    }

    menu_loop("ADMIN MENU", action_menu, s)


def allocate_action(s: Services):
    patients = s.admin.list_patients()
    mhwps = s.admin.list_mhwps()
    mhwp_names = {mhwp.id: f"Dr {mhwp.first_name} {mhwp.last_name}" for mhwp in mhwps}
    selected_patient_index = ask_choice(
        f"Which patient? [1-{len(patients)}, 0 to go back]: ",
        [
            f"{patient.first_name} {patient.last_name} | {patient.username} -> {mhwp_names.get(patient.mhwp_id,'(unallocated)')}"
            for patient in patients
        ],
    )
    selected_patient = patients[selected_patient_index]
    if selected_patient.mhwp_id:
        resume = ask_yes_no("Patient is already assigned. Continue? [y/N]: ")
        if not resume:
            return
    selected_mhwp_index = ask_choice(
        f"Allocate {selected_patient.first_name} {selected_patient.last_name} to? [1-{len(mhwps)}, 0 to go back]: ",
        [
            f"{mhwp.username} Dr {mhwp.first_name} {mhwp.last_name} {'(disabled)' if mhwp.is_disabled else ''}"
            for mhwp in mhwps
        ],
    )
    selected_mhwp = mhwps[selected_mhwp_index]
    if selected_patient.mhwp_id:  # patient has mhwp already
        if selected_patient.mhwp_id == selected_mhwp.id:
            info(
                f"{selected_patient.first_name} {selected_patient.last_name} is already assigned to Dr {selected_mhwp.first_name} {selected_mhwp.last_name}."
            )
            return
        warn(
            "Appointments with the patient's previous MHWP will be cancelled and cannot be recovered."
        )
        if not ask_yes_no(
            f"Reallocate {selected_patient.first_name} {selected_patient.last_name}? [y/N]: "
        ):
            return
    s.admin.allocate(selected_patient.id, selected_mhwp.id)
    ok(
        f"{selected_patient.first_name} {selected_patient.last_name} is now assigned to Dr {selected_mhwp.first_name} {selected_mhwp.last_name}."
    )


def edit_user_action(s: Services):
    editable_attributes = {
        "patient": [
            ("First name", "first_name", ask_name),
            ("Last name", "last_name", ask_name),
            ("Email", "email", ask_email),
            ("Emergency email", "emergency_email", ask_email),
            ("Conditions", "conditions", ask_conditions),
        ],
        "mhwp": [
            ("First name", "first_name", ask_name),
            ("Last name", "last_name", ask_name),
            ("Email", "email", ask_email),
            (
                f"Specialisation (max {MAX_LEN_SPECIALISATION})",
                "specialisation",
                ask_specialisation,
            ),
        ],
    }
    all_users = s.admin.list_users()
    selected_user_index = ask_choice(
        f"Which user? [1-{len(all_users)}, 0 to go back]: ",
        [
            f"{user.first_name} {user.last_name} | {user.username} ({user.role})"
            for user in all_users
        ],
    )
    selected_user = all_users[selected_user_index].to_dict()
    print(f"Editing {selected_user['first_name']} {selected_user['last_name']}")
    changes = {}
    print("Press enter to keep a value, 0 to cancel")
    for label, attribute, handler in editable_attributes[selected_user["role"]]:
        current_value = selected_user[attribute]
        displayed = ", ".join(current_value) if isinstance(current_value, list) else current_value
        prompt = f"{label} [{displayed}]: "
        if attribute == "email":
            change = ask_email(prompt, optional=True, repo=s.admin.repo, user_id=selected_user["id"])
        else:
            change = handler(prompt, optional=True)
        if change is not None:
            changes[attribute] = change
    if not changes:
        info("No changes made.")
        return
    s.admin.edit_user(selected_user["id"], **changes)
    ok("Changes saved successfully.")


def set_disabled_action(s: Services):
    all_users = s.admin.list_users()
    selected_user_index = ask_choice(
        f"Which user? [1-{len(all_users)}, 0 to go back]: ",
        [
            f"{user.first_name} {user.last_name} | {user.username} ({user.role}) [{'disabled' if user.is_disabled else 'enabled'}]"
            for user in all_users
        ],
    )
    selected_user = all_users[selected_user_index].to_dict()
    if not ask_yes_no(
        f"Update access for {selected_user['first_name']} {selected_user['last_name']}? [y/N]: "
    ):
        info("No changes were made to the user.")
        return
    s.admin.set_disabled(
        selected_user["id"], False if selected_user["is_disabled"] else True
    )
    ok("Changes saved successfully.")


def delete_action(s: Services):
    users = s.admin.list_users()
    selected_index = ask_choice(
        f"Which user? [1-{len(users)}, 0 to go back]: ",
        [
            f"{user.first_name} {user.last_name} | {user.username} ({user.role})"
            for user in users
        ],
    )
    selected = users[selected_index]
    if selected.role == "mhwp":
        warn(
            "Their appointments will be deleted and their patients will become unallocated."
        )
    else:
        warn("Their appointments, moods, journals and assessments will be deleted.")
    if not ask_yes_no(f"Delete {selected.full_name()}? This cannot be undone. [y/N]: "):
        return
    s.admin.delete_user(selected.id)
    ok(f"{selected.full_name()} has been deleted.")


def audit_log_action(s: Services) -> None:
    entries = summarise_account_deletions(s.admin.audit_history())
    if not entries:
        info("No audit entries yet.")
        return

    print("\nAUDIT LOG (newest first)")
    page_size = 20
    for start in range(0, len(entries), page_size):
        for entry in entries[start : start + page_size]:
            try:
                # Also accept UTC timestamps saved by the earlier audit implementation.
                timestamp = human(
                    datetime.fromisoformat(entry["timestamp"]).astimezone()
                )
            except ValueError as error:
                raise errors.DataFileError(
                    "The audit log contains an invalid timestamp."
                ) from error
            print(f"{timestamp} | {entry['actor']} | {entry['description']}")
        if start + page_size < len(entries) and not ask_yes_no(
            "Show older entries? [y/N]: "
        ):
            return

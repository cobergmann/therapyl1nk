"""Admin options A-b (edit a user's details) and A-c (delete a user) (P1).

admin_menu.py (P2) only lists these two functions; their code lives here, so
P1 and P2 never edit the same file.
"""

from typing import Callable, Dict, List

from app.cli.prompts import ask, ask_choice, ask_yes_no, info, ok, print_header
from app.models.user import User
from app.utils import validators
from app.utils.constants import SPECIALISATION_MAX_LEN, Role
from app.utils.errors import NotFound

FIELD_LABELS = {
    "first_name": "First name",
    "last_name": "Last name",
    "email": "Email",
    "emergency_email": "Emergency contact email",
    "specialisation": "Specialisation",
}


def action_edit_user(session, s) -> None:
    """A-b: pick an MHWP or a patient, then go through their details one by one.
    Enter keeps a value; each new value is checked straight away and asked again
    if it is wrong; b goes back without saving anything (q logs out)."""
    print_header("Edit a user's details")
    user = _choose_user(s, "Edit which user?")
    print(f"Editing {user.username} ({user.full_name}). Nothing is saved until the last question.")
    changes = {}
    for name in s.users.editable_fields(user):
        current = getattr(user, name)
        value = ask(f"{FIELD_LABELS[name]} (now: {current or '-'})", _validator_for(name),
                    optional=True, enter="keep")
        if value is not None and value != current:
            changes[name] = value
    if not changes:
        info("Nothing changed.")
        return
    updated = s.users.edit_user(user.id, **changes)
    summary = ", ".join(f"{FIELD_LABELS[name].lower()}: {getattr(updated, name)}" for name in changes)
    ok(f"Saved {updated.username} - {summary}.")


def action_delete_user(session, s) -> None:
    """A-c: pick an MHWP or a patient, say what is deleted with them, then ask
    twice: a y/n question and typing the username."""
    print_header("Delete a user")
    user = _choose_user(s, "Delete which user?")
    impact = s.users.deletion_impact(user.id)
    print(f"This permanently deletes {user.username} ({user.full_name}).")
    for line in _impact_lines(user, impact):
        print(f"  - {line}")
    if not ask_yes_no("Delete this user?", default=False):
        info("Cancelled. Nothing was deleted.")
        return
    typed = ask(f"Type the username ({user.username}) to confirm", optional=True, enter="cancel")
    if (typed or "").lower() != user.username.lower():
        info("The username did not match. Nothing was deleted.")
        return
    s.users.delete_user(user.id)
    ok(f"Deleted {user.username} ({user.full_name}).")


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def _choose_user(s, prompt: str) -> User:
    """Numbered list of every MHWP and patient; returns the one picked."""
    users = [user for user in s.users.list_users() if user.role != Role.ADMIN]
    if not users:
        raise NotFound("There are no MHWPs or patients.")
    return users[ask_choice(prompt, [_describe(user) for user in users])]


def _describe(user: User) -> str:
    role = "MHWP" if user.role == Role.MHWP else "patient"
    status = "  (disabled)" if user.is_disabled else ""
    return f"{user.username:<10} {user.full_name:<24} {role}{status}"


def _validator_for(name: str) -> Callable:
    """The validator for one field (looked up when called, so P2's code is used)."""
    if name in ("first_name", "last_name"):
        return lambda text: validators.validate_name(text)
    if name in ("email", "emergency_email"):
        return lambda text: validators.validate_email(text)
    return lambda text: validators.validate_text(text, SPECIALISATION_MAX_LEN)


def _impact_lines(user: User, impact: Dict[str, int]) -> List[str]:
    if user.role == Role.PATIENT:
        return [f"{_count(impact['appointments'], 'appointment')}, "
                f"{_count(impact['moods'], 'mood entry', 'mood entries')} and "
                f"{_count(impact['journals'], 'journal entry', 'journal entries')} "
                "are deleted too."]
    lines = [f"{_count(impact['appointments'], 'appointment')} with this MHWP are deleted too."]
    if impact["patients_unallocated"]:
        lines.append(f"{_count(impact['patients_unallocated'], 'patient')} will have no MHWP "
                     "until you allocate a new one.")
    return lines


def _count(number: int, singular: str, plural: str = "") -> str:
    word = singular if number == 1 else (plural or singular + "s")
    return f"{number} {word}"

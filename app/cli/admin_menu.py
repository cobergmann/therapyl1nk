"""Admin menu. P2 owns allocate, edit, disable and delete. P5 owns the summary."""

from __future__ import annotations

from app.cli import prompts
from app.services.auth import Session
from app.utils import errors


def run(session: Session, s: Services) -> None:
    """Show the admin menu until the user logs out."""
    actions = {
        1: action_allocate,
        2: action_edit_user,
        3: action_toggle_disabled,
        4: action_delete_user,
        5: action_summary,
    }
    while True:
        _print_menu()
        try:
            choice = _ask_in_range("Choose [0-5]", 0, 5)
        except prompts.Back:
            return
        if choice == 0:
            return
        try:
            actions[choice](session, s)
        except prompts.Back:
            continue
        except errors.AppError as error:
            prompts.fail(str(error))


def action_allocate(session: Session, s: Services) -> None:
    """A-a. Allocate one patient to one MHWP."""
    prompts.info("coming soon")


def action_edit_user(session: Session, s: Services) -> None:
    """A-b. Edit an MHWP or a patient."""
    prompts.info("coming soon")


def action_toggle_disabled(session: Session, s: Services) -> None:
    """A-d. Disable or enable an MHWP or a patient."""
    prompts.info("coming soon")


def action_delete_user(session: Session, s: Services) -> None:
    """A-c. Delete an MHWP or a patient and their related records."""
    prompts.info("coming soon")


def action_summary(session: Session, s: Services) -> None:
    """A-e. Print this week's patient, MHWP and booking summary."""
    analytics = getattr(s, "analytics", None)
    if analytics is None:
        prompts.info("coming soon")
        return
    _print_summary(analytics.admin_summary())


def _print_menu() -> None:
    print("ADMIN MENU")
    print(" 1  Allocate a patient to an MHWP")
    print(" 2  Edit a user")
    print(" 3  Disable / enable a user")
    print(" 4  Delete a user")
    print(" 5  Summary")
    print(" 0  Log out")


def _print_summary(summary: dict) -> None:
    """Print A-e in the layout from the interface preview."""
    week = summary["week_start"].strftime("%a %d %b %Y")
    print(f"SUMMARY  (week of {week})")
    print(
        f" Patients: {summary['patients']}   MHWPs: {summary['mhwps']}   "
        f"Unallocated: {summary['unallocated']}   Disabled users: {summary['disabled']}"
    )
    print(f" {'MHWP':<18} {'Patients':<10} Confirmed this week")
    for row in summary["per_mhwp"]:
        print(f" {row['name']:<18} {row['patients']:<10} {row['confirmed_this_week']}")


def _ask_in_range(prompt: str, lo: int, hi: int) -> int:
    """Read a whole number in range. Uses prompts.ask_int once that function exists."""
    try:
        return prompts.ask_int(prompt, lo, hi)
    except NotImplementedError:
        pass
    while True:
        raw = input(prompt + ": ").strip()
        if raw.lower() == "q":
            raise prompts.Back
        if raw.isdigit() and lo <= int(raw) <= hi:
            return int(raw)
        prompts.fail(f"Please enter a whole number between {lo} and {hi}.")

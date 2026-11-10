"""Admin menu (P2).

This file lists the admin options; each option's code lives with its owner:
A-a and A-d here (P2), A-b and A-c in users_menu.py (P1), A-e in
dashboard_menu.py (P5). Every action has the signature action(session, s).
"""

from app.cli import dashboard_menu, users_menu
from app.cli.prompts import run_menu


def run(session, s) -> None:
    run_menu("Admin menu", [
        ("Allocate a patient to an MHWP", action_allocate),       # A-a  P2
        ("Edit a user's details", users_menu.action_edit_user),   # A-b  P1
        ("Disable or enable a user", action_toggle_disabled),     # A-d  P2
        ("Delete a user", users_menu.action_delete_user),         # A-c  P1
        ("Summary", dashboard_menu.action_admin_summary),         # A-e  P5
    ], session, s, main=True)


def action_allocate(session, s) -> None:
    """A-a: pick a patient (show their current MHWP), pick an MHWP; if the patient
    already has a different MHWP, ask before moving them; then s.admin.allocate()."""
    raise NotImplementedError("P2: allocate (A-a)")


def action_toggle_disabled(session, s) -> None:
    """A-d: pick an MHWP or a patient, show whether they are disabled, ask to
    confirm, then s.admin.set_disabled(user_id, not user.is_disabled)."""
    raise NotImplementedError("P2: disable / enable (A-d)")

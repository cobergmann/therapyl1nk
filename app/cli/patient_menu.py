"""Patient menu (P3).

P-a to P-d are written here (P3); the Appointments option is P4's code in
booking_menu.py (and the emails it triggers are P6's).
Every action has the signature action(session, s).
"""

from app.cli import booking_menu
from app.cli.prompts import run_menu


def run(session, s) -> None:
    run_menu("Patient menu", [
        ("My profile", action_profile),                                # P-a  P3
        ("Log today's mood", action_log_mood),                         # P-b  P3
        ("Journal", action_journal),                                   # P-c  P3
        ("Meditation & relaxation resources", action_resources),       # P-d  P3
        ("Appointments", booking_menu.action_patient_appointments),    # P-e  P4
    ], session, s, main=True)


def action_profile(session, s) -> None:
    """P-a: show name, email, emergency contact email and the allocated MHWP;
    then let the patient edit them (Enter keeps a value) via s.patient.update_profile()."""
    raise NotImplementedError("P3: my profile (P-a)")


def action_log_mood(session, s) -> None:
    """P-b: show the six levels with names and colours (constants.MOOD_LEVELS),
    read 1-6 and an optional comment, then s.patient.log_mood(). On AlreadyExists
    ask "Overwrite?" (prompts.ask_yes_no) and call again with overwrite=True."""
    raise NotImplementedError("P3: log today's mood (P-b)")


def action_journal(session, s) -> None:
    """P-c: sub-menu (prompts.run_menu; its prompt is "Choose [1-2, b = back, q = log out]"):
    1 Write a new entry (prompts.ask_multiline; empty -> "[i] Nothing entered, not saved.")
    2 Read my entries (newest first, with date and time)."""
    raise NotImplementedError("P3: journal (P-c)")


def action_resources(session, s) -> None:
    """P-d: ask for a keyword, list s.resources.search(keyword) (title, minutes,
    kind, source), and open the chosen one in the browser. No match -> say so
    and suggest a few tags."""
    raise NotImplementedError("P3: meditation resources (P-d)")

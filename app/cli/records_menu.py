from __future__ import annotations

from app.cli.prompts import (
    Back,
    ask_choice,
    ask_conditions,
    ask_multiline,
    info,
    menu_loop,
    ok,
    show_table,
    pause,
)
from app.cli.assessment_menu import show_reliable_changes
from app.services.mhwp import MHWPService


def run(service: MHWPService) -> None:
    """List assigned patients and open their records."""
    print("PATIENT RECORDS")
    while True:
        patients = service.my_patients()
        if not patients:
            info("You do not have any assigned patients.")
            return

        try:
            selected = ask_choice(
                "Select a patient [0 to go back]: ",
                [f"{patient.full_name()} ({patient.username})" for patient in patients],
            )
        except Back:
            return

        _patient_record_menu(service, patients[selected].id)

def _patient_record_menu(service: MHWPService, patient_id: int) -> None:
    """Show one patient's record above small menu, redraw record after each action."""
    read_only = service.user.is_disabled

    def redraw() -> None:
        _show_record(service.record(patient_id))
        if read_only:
            info("Read-only: your account is disabled.")

    actions = {0: ("Back", None)}
    if not read_only:
        actions[1] = ("Add conditions", _add_conditions)
        actions[2] = ("Add note", _add_note)

    menu_loop("PATIENT RECORD", actions, service, patient_id, before=redraw)


def _add_conditions(service: MHWPService, patient_id: int) -> None:
    conditions = ask_conditions(
        "Choose conditions to add by number (separate multiple "
        "numbers with commas, or 0 to go back with no action): ",
        optional=True,
        allow_clear=False,
    )
    if conditions is not None:
        service.add_conditions(patient_id, conditions)
        ok("Conditions saved.")
        pause()

def _add_note(service: MHWPService, patient_id: int) -> None:
    try:
        note = ask_multiline(
            "Enter the note. Finish with an empty line; leave it empty to cancel."
        )
    except Back:
        info("No note was added.")
        return
    service.add_note(patient_id, note)
    ok("Note added.")
    pause()

def _show_record(record: dict) -> None:
    patient = record["patient"]
    print()
    print(f"Patient: {patient['full_name']} ({patient['username']})")
    print(f"Email: {patient['email']}")
    print(f"Emergency contact: {patient['emergency_email']}")
    print("Conditions: " + (", ".join(record["conditions"]) or "None recorded"))

    notes = record["notes"]
    print("\nNotes")
    if notes:
        for note in notes:
            print(f"{note.get('date', '')} - {note.get('author', '')}")
            print(f"{note.get('text', '')}")
    else:
        print("No notes recorded.")

    moods = record["recent_moods"]
    print("\nRecent moods")
    show_table(
        ["Date", "Level", "Comment"],
        [
            [mood.get("date", ""), mood.get("level", ""), mood.get("comment", "")]
            for mood in moods
        ],
    )

    assessments = record["assessments"]
    print("\nQuestionnaire history")
    show_table(
        ["Questionnaire", "Date", "Score", "Band"],
        [
            [
                assessment.get("kind", ""),
                assessment.get("taken_at", ""),
                assessment.get("total", ""),
                assessment.get("band", ""),
            ]
            for assessment in assessments
        ],
    )
    show_reliable_changes(record["reliable_changes"])

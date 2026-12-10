from __future__ import annotations

from app.cli.prompts import (
    Back,
    ask_choice,
    ask_conditions,
    ask_int,
    ask_multiline,
    fail,
    info,
    ok,
    print_menu,
    show_table,
    pause,
)
from app.cli.assessment_menu import show_reliable_changes
from app.services.mhwp import MHWPService
from app.utils.errors import AppError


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
    while True:
        try:
            record = service.record(patient_id)
            _show_record(record)
            actions = {}
            if service.user.is_disabled:
                info("Read-only: your account is disabled.")
            else:
                actions = {
                    1: "Add conditions",
                    2: "Add note",
                }
            actions[0] = "Back"
            print_menu("PATIENT RECORD", actions)
            choice = ask_int(f"Choose [0-{max(actions)}]: ", 0, max(actions))
            if choice == 0:
                return
            if choice == 1:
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
            elif choice == 2:
                try:
                    note = ask_multiline(
                        "Enter the note. Finish with an empty line; leave it empty to cancel."
                    )
                except Back:
                    info("No note was added.")
                    continue
                service.add_note(patient_id, note)
                ok("Note added.")
                pause()
        except Back:
            return
        except AppError as error:
            fail(str(error))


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

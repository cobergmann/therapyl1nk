from __future__ import annotations

from typing import TYPE_CHECKING

from app.cli.prompts import (
    Back,
    ask_int,
    fail,
    info,
    ok,
    print_menu,
    show_table,
)
from app.services.assessment import AssessmentService, load_questionnaires
from app.utils.dates import datetime_from_str, human
from app.utils.errors import AppError

if TYPE_CHECKING:
    from app.cli.app import Services


def run(s: Services) -> None:
    service = getattr(s, "assessment", None)
    if service is None:
        info("Questionnaires are unavailable.")
        return

    while True:
        print_menu(
            "QUESTIONNAIRES",
            {
                1: "Complete PHQ-9",
                2: "Complete GAD-7",
                3: "View my assessment history",
                0: "Back",
            },
        )
        try:
            choice = ask_int("Choose [0-3, q to go back]: ", 0, 3)
        except Back:
            return
        if choice == 0:
            return

        try:
            if choice == 1:
                _take(service, "PHQ9")
            elif choice == 2:
                _take(service, "GAD7")
            else:
                _show_history(service)
        except Back:
            continue
        except AppError as error:
            fail(str(error))


def _take(service: AssessmentService, kind: str) -> None:
    questionnaire = load_questionnaires()[kind]
    print()
    print(questionnaire["title"])
    print(questionnaire["period"])
    print(questionnaire["instructions"])
    print(questionnaire["disclaimer"])

    answers: list[int] = []
    for number, question in enumerate(questionnaire["questions"], start=1):
        print(f"\n{number}. {question}")
        for option_number, option in enumerate(questionnaire["options"], start=1):
            print(f"  {option_number}. {option}")
        answers.append(ask_int("Response [1-4, q to cancel]: ", 1, 4) - 1)

    assessment = service.take(kind, answers)
    ok(f"Score: {assessment.total} ({assessment.band})")
    info(questionnaire["disclaimer"])


def _show_history(service: AssessmentService) -> None:
    assessments = service.history(service.user.id)
    if not assessments:
        info("No completed questionnaires yet.")
        return

    questionnaires = load_questionnaires()
    show_table(
        ["Questionnaire", "Completed", "Score", "Band"],
        [
            [
                questionnaires[assessment.kind]["title"],
                human(datetime_from_str(assessment.taken_at)),
                assessment.total,
                assessment.band,
            ]
            for assessment in assessments
        ],
    )

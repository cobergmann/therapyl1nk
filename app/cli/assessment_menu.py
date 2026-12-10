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
from app.services.assessment import (
    AssessmentService,
    ReliableChangeResult,
    load_questionnaires,
    reliable_changes,
)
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
            choice = ask_int("Choose [0-3]: ", 0, 3)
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
            print(f"  {option_number} {option}")
        answers.append(ask_int("Response [1-4, 0 to cancel]: ", 1, 4) - 1)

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
    show_reliable_changes(reliable_changes(assessments))


def show_reliable_changes(results: list[ReliableChangeResult]) -> None:
    questionnaires = load_questionnaires()
    print("\nReliable change (earliest to latest recorded score)")
    show_table(
        [
            "Questionnaire",
            "First score",
            "Latest score",
            "Change",
            "Threshold",
            "Result",
        ],
        [
            [
                questionnaires[result["kind"]]["title"],
                _score_with_date(result["first_score"], result["first_taken_at"]),
                _score_with_date(result["latest_score"], result["latest_taken_at"]),
                f"{result['change']:+d}" if result["change"] is not None else "-",
                f"{result['threshold']} points",
                result["outcome"],
            ]
            for result in results
        ],
    )
    info("Change is latest minus first; lower scores indicate improvement.")


def _score_with_date(score_value: int | None, taken_at: str | None) -> str:
    if score_value is None or taken_at is None:
        return "-"
    return f"{score_value} ({human(datetime_from_str(taken_at))})"

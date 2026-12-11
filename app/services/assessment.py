from __future__ import annotations

import json
from json import JSONDecodeError
from pathlib import Path
from typing import Optional, TypedDict, cast

from app.models.assessment import Assessment
from app.services.base import BaseService
from app.utils.dates import now_str
from app.utils.errors import (
    DataFileError,
    NotFound,
    PermissionDenied,
    ValidationError,
)


QUESTIONNAIRES_PATH = (
    Path(__file__).resolve().parents[2] / "resources" / "questionnaires.json"
)


class ScoreBand(TypedDict):
    min: int
    max: int
    label: str


class Questionnaire(TypedDict):
    title: str
    period: str
    instructions: str
    disclaimer: str
    options: list[str]
    questions: list[str]
    bands: list[ScoreBand]


class QuestionnaireSet(TypedDict):
    PHQ9: Questionnaire
    GAD7: Questionnaire


class ReliableChangeResult(TypedDict):
    kind: str
    first_score: int | None
    first_taken_at: str | None
    latest_score: int | None
    latest_taken_at: str | None
    change: int | None
    threshold: int
    outcome: str


RELIABLE_CHANGE_THRESHOLDS = {"PHQ9": 6, "GAD7": 4}


def load_questionnaires() -> QuestionnaireSet:
    """Load PHQ-9 and GAD-7 questions and score bands."""
    try:
        with QUESTIONNAIRES_PATH.open(encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, JSONDecodeError) as error:
        raise DataFileError("Could not load questionnaire definitions.") from error

    if type(data) is not dict or set(data) != {"PHQ9", "GAD7"}:
        raise DataFileError("Questionnaire definitions must include PHQ9 and GAD7.")

    for kind, question_count in (("PHQ9", 9), ("GAD7", 7)):
        questionnaire = data[kind]
        if (
            type(questionnaire) is not dict
            or any(
                type(questionnaire.get(field)) is not str
                or not questionnaire[field].strip()
                for field in ("title", "period", "instructions", "disclaimer")
            )
            or not _is_string_list(questionnaire.get("options"), 4)
            or not _is_string_list(questionnaire.get("questions"), question_count)
            or type(questionnaire.get("bands")) is not list
            or not questionnaire["bands"]
        ):
            raise DataFileError(f"The {kind} questionnaire definition is invalid.")

        expected_min = 0
        for band in questionnaire["bands"]:
            if (
                type(band) is not dict
                or type(band.get("min")) is not int
                or type(band.get("max")) is not int
                or type(band.get("label")) is not str
                or not band["label"].strip()
                or band["min"] != expected_min
                or band["max"] < band["min"]
            ):
                raise DataFileError(f"The {kind} score bands are invalid.")
            expected_min = band["max"] + 1
        if expected_min != question_count * 3 + 1:
            raise DataFileError(
                f"The {kind} score bands do not cover every possible total."
            )

    return cast(QuestionnaireSet, data)


def _is_string_list(value: object, expected_length: int) -> bool:
    return (
        type(value) is list
        and len(value) == expected_length
        and all(type(item) is str and item.strip() for item in value)
    )


def score(kind: str, answers: list[int]) -> tuple[int, str]:
    """Sum answers and return the corresponding score band."""
    questionnaires = load_questionnaires()
    if kind not in questionnaires:
        raise ValidationError("Choose either PHQ-9 or GAD-7.")

    questionnaire = questionnaires[kind]
    if type(answers) is not list or len(answers) != len(questionnaire["questions"]):
        raise ValidationError(
            f"{questionnaire['title']} requires "
            f"{len(questionnaire['questions'])} answers."
        )
    if any(type(answer) is not int or not 0 <= answer <= 3 for answer in answers):
        raise ValidationError("Each answer must be a whole number from 0 to 3.")

    total = sum(answers)
    for band in questionnaire["bands"]:
        if band["min"] <= total <= band["max"]:
            return total, band["label"]
    raise DataFileError(f"No score band is defined for {kind} total {total}.")


def reliable_changes(
    assessments: list[Assessment],
) -> list[ReliableChangeResult]:
    """Compare the earliest and latest scores for each questionnaire."""
    results = []
    for kind, threshold in RELIABLE_CHANGE_THRESHOLDS.items():
        matching = sorted(
            (assessment for assessment in assessments if assessment.kind == kind),
            key=lambda assessment: (assessment.taken_at, assessment.id),
        )
        first = matching[0] if len(matching) >= 2 else None
        latest = matching[-1] if matching else None
        change = latest.total - first.total if first and latest else None

        if change is None:
            outcome = f"Need 2 scores ({len(matching)} found)"
        elif change <= -threshold:
            outcome = "Reliable improvement"
        elif change >= threshold:
            outcome = "Reliable deterioration"
        else:
            outcome = "No reliable change"

        results.append(
            {
                "kind": kind,
                "first_score": first.total if first else None,
                "first_taken_at": first.taken_at if first else None,
                "latest_score": latest.total if latest else None,
                "latest_taken_at": latest.taken_at if latest else None,
                "change": change,
                "threshold": threshold,
                "outcome": outcome,
            }
        )
    return results


class AssessmentService(BaseService):
    def __init__(self, repo, session) -> None:
        super().__init__(repo, session)
        if self.user.role not in ("patient", "mhwp"):
            raise PermissionDenied("Only patients and MHWPs can access assessments.")

    def take(self, kind: str, answers: list[int]) -> Assessment:
        """Score and save an assessment for the current patient."""
        self._require_role("patient")
        self._require_active()
        total, band = score(kind, answers)
        assessment = Assessment(
            id=0,
            patient_id=self.user.id,
            kind=kind,
            answers=list(answers),
            total=total,
            band=band,
            taken_at=now_str(),
        )
        assessment.id = self.repo.add("assessments", assessment.to_dict(), actor=self.user)
        return assessment

    def history(
        self, patient_id: int, kind: Optional[str] = None
    ) -> list[Assessment]:
        """Return a patient's assessment history, optionally filtered by kind."""
        if kind is not None and kind not in load_questionnaires():
            raise ValidationError("Choose either PHQ-9 or GAD-7.")

        patient = self.repo.get("users", patient_id)
        if patient is None or patient.get("role") != "patient":
            raise NotFound("Patient account not found.")

        if self.user.role == "patient":
            if self.user.id != patient_id:
                raise PermissionDenied("You can only view your own assessment history.")
        elif patient.get("mhwp_id") != self.user.id:
            raise PermissionDenied("You can only view assessments for your patients.")

        records = self.repo.find("assessments", patient_id=patient_id)
        if kind is not None:
            records = [record for record in records if record.get("kind") == kind]

        assessments = []
        for record in records:
            assessment = Assessment.from_dict(record)
            expected_total, expected_band = score(
                assessment.kind, assessment.answers
            )
            if (assessment.total, assessment.band) != (
                expected_total,
                expected_band,
            ):
                raise DataFileError(
                    "A saved assessment has an incorrect score or score band."
                )
            assessments.append(assessment)
        return sorted(
            assessments,
            key=lambda assessment: (assessment.taken_at, assessment.id),
            reverse=True,
        )

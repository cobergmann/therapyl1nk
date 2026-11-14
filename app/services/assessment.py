from __future__ import annotations

from typing import Optional, TypedDict

from app.models.assessment import Assessment
from app.services.base import BaseService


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


def load_questionnaires() -> QuestionnaireSet:
    """Load PHQ-9 and GAD-7 questions and score bands."""
    raise NotImplementedError


def score(kind: str, answers: list[int]) -> tuple[int, str]:
    """Sum answers and return the corresponding score band."""
    raise NotImplementedError


class AssessmentService(BaseService):
    def take(self, kind: str, answers: list[int]) -> Assessment:
        """Score and save an assessment for the current patient."""
        raise NotImplementedError

    def history(
        self, patient_id: int, kind: Optional[str] = None
    ) -> list[Assessment]:
        """Return a patient's assessment history, optionally filtered by kind."""
        raise NotImplementedError


from __future__ import annotations

from app.models.user import Patient
from app.services.assessment import AssessmentService, reliable_changes
from app.services.base import BaseService
from app.utils.dates import today_str
from app.utils.errors import NotFound, PermissionDenied, ValidationError
from app.utils.validators import validate_conditions, validate_text


class MHWPService(BaseService):
    def __init__(self, repo, session) -> None:
        super().__init__(repo, session)
        self._require_role("mhwp")

    def _allocated_patient(self, patient_id: int) -> Patient:
        """Get a patient only if they are allocated to this MHWP."""
        data = self.repo.get("users", patient_id)

        if data is None or data.get("role") != "patient":
            raise NotFound("Patient not found.")

        if data.get("mhwp_id") != self.user.id:
            raise PermissionDenied(
                "You can only access patients allocated to you."
            )

        return Patient.from_dict(data)

    def my_patients(self) -> list[Patient]:
        """Return patients allocated to this MHWP."""
        self._require_role("mhwp")

        records = self.repo.find(
            "users",
            role="patient",
            mhwp_id=self.user.id
        )

        patients = [Patient.from_dict(data) for data in records]

        return sorted(
            patients,
            key=lambda patient: (
                patient.last_name.lower(),
                patient.first_name.lower(),
                patient.id,
            ),
        )

    def set_conditions(
        self, patient_id: int, conditions: list[str]
    ) -> Patient:
        """Validate and save conditions for an allocated patient."""
        self._require_active()
        patient = self._allocated_patient(patient_id)

        patient.conditions = self._validated_conditions(conditions)

        self.repo.update("users", patient.to_dict(), actor=self.user)

        return patient

    def add_conditions(
        self, patient_id: int, conditions: list[str]
    ) -> Patient:
        """Add conditions for an allocated patient, keeping existing ones."""
        self._require_active()
        patient = self._allocated_patient(patient_id)
        additions = self._validated_conditions(conditions)

        if not additions:
            raise ValidationError("Choose at least one condition to add.")

        patient.conditions = validate_conditions(
            [*patient.conditions, *additions]
        )

        self.repo.update("users", patient.to_dict(), actor=self.user)

        return patient

    @staticmethod
    def _validated_conditions(conditions: list[str]) -> list[str]:
        if not isinstance(conditions, list) or any(
            not isinstance(condition, str) for condition in conditions
        ):
            raise ValidationError(
                "Conditions must be a list of condition names."
            )
        return validate_conditions(conditions) if conditions else []

    def add_note(self, patient_id: int, text: str) -> Patient:
        """Append a dated, attributed note to a patient's record."""
        self._require_active()
        patient = self._allocated_patient(patient_id)

        if not isinstance(text, str):
            raise ValidationError("The note must be text.")

        note_text = validate_text(text, max_len=5000)

        if not note_text.strip():
            raise ValidationError("The note cannot be empty.")

        patient.notes.append(
            {
                "date": today_str(),
                "author": self.user.full_name(),
                "text": note_text,
            }
        )

        self.repo.update("users", patient.to_dict(), actor=self.user)

        return patient

    def record(self, patient_id: int) -> dict:
        """Return patient details, notes, moods and assessments."""
        patient = self._allocated_patient(patient_id)

        moods = self.repo.find(
            "moods",
            patient_id=patient.id
        )

        recent_moods = sorted(
            moods,
            key=lambda entry: (
                entry.get("date", ""),
                entry.get("created_at", "")
            ),
            reverse=True,
        )[:5]

        assessment_history = AssessmentService(self.repo, self.session).history(
            patient.id
        )
        assessments = [assessment.to_dict() for assessment in assessment_history]

        # Return only details needed by the records menu.
        # Never expose password hashes or salts.
        return {
            "patient": {
                "id": patient.id,
                "username": patient.username,
                "full_name": patient.full_name(),
                "email": patient.email,
                "emergency_email": patient.emergency_email,
                "mhwp_id": patient.mhwp_id,
            },
            "conditions": list(patient.conditions),
            "notes": list(patient.notes),
            "recent_moods": recent_moods,
            "assessments": assessments,
            "reliable_changes": reliable_changes(assessment_history),
        }

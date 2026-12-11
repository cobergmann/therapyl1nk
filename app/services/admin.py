from datetime import datetime

from app.services.base import BaseService
from app.services.auth import Session
from app.storage.audit import AUDIT_LOG
from app.storage.repository import Repository
from app.models.user import Patient, MHWP, User, user_from_dict
from app.utils.errors import DataFileError, NotFound, ValidationError
from app.utils.validators import (
    validate_name,
    validate_email,
    validate_conditions,
    validate_text,
)
from app.utils.constants import MAX_LEN_SPECIALISATION
from app.utils.dates import datetime_from_str

from app.services.booking import BookingService

_VALIDATORS = {
    "first_name": validate_name,
    "last_name": validate_name,
    "email": validate_email,
    "emergency_email": validate_email,
    "conditions": validate_conditions,
    "specialisation": lambda v: validate_text(v, MAX_LEN_SPECIALISATION),
}

_EDITABLE = {
    "mhwp": {"first_name", "last_name", "email", "specialisation"},
    "patient": {"first_name", "last_name", "email", "emergency_email", "conditions"},
}


class AdminService(BaseService):
    def __init__(self, repo: Repository, session: Session):
        super().__init__(repo, session)
        self._require_role("admin")

    def list_patients(self) -> list[Patient]:
        return sorted(
            [
                user_from_dict(patient)
                for patient in self.repo.find("users", role="patient")
            ],
            key=lambda x: x.last_name,
        )

    def list_mhwps(self) -> list[MHWP]:
        return sorted(
            [user_from_dict(mhwp) for mhwp in self.repo.find("users", role="mhwp")],
            key=lambda x: x.last_name,
        )

    def list_users(self) -> list[User]:
        return sorted(
            self.list_patients() + self.list_mhwps(),
            key=lambda x: x.last_name,
        )

    def allocate(self, patient_id: int, mhwp_id: int) -> Patient:
        self._require_active()
        result = self.repo.get("users", patient_id)
        if not result or result["role"] != "patient":
            raise NotFound("A patient with this ID could not be found.")
        else:
            patient = user_from_dict(result)
        result = self.repo.get("users", mhwp_id)
        if not result or result["role"] != "mhwp":
            raise NotFound("An MHWP with this ID could not be found.")
        else:
            if patient.mhwp_id == mhwp_id:
                return patient  # no reallocation needed
            # reallocation clears all patient's appointments with the old mhwp
            result = self.repo.find(
                "appointments", patient_id=patient_id, mhwp_id=patient.mhwp_id
            )
            appointment_ids = [
                a["id"]
                for a in result
                if datetime_from_str(a["start"]) > datetime.now()
                and a["status"] in ("REQUESTED", "CONFIRMED")
            ]
            if appointment_ids:
                self.booking = BookingService(self.repo, self.session)
                for appointment_id in appointment_ids:
                    self.booking.cancel(
                        appointment_id, "The patient has been reallocated"
                    )

            patient.mhwp_id = mhwp_id
            self.repo.update("users", patient.to_dict(), actor=self.user)

        return patient

    def edit_user(self, user_id: int, **fields) -> User:
        self._require_active()
        result = self.repo.get("users", user_id)
        if not result:
            raise NotFound("A user with this ID could not be found.")
        else:
            user = user_from_dict(result)
        for key, value in fields.items():
            if key not in _EDITABLE[user.role]:
                raise ValidationError(f"{key} is not editable on a {user.role}.")
            setattr(user, key, _VALIDATORS[key](value))
        self.repo.update("users", user.to_dict(), actor=self.user)
        return user

    def set_disabled(self, user_id: int, disabled: bool) -> User:
        self._require_active()
        result = self.repo.get("users", user_id)
        if not result:
            raise NotFound("A user with this ID could not be found.")
        if result["role"] == "admin":
            raise ValidationError("An admin user cannot be disabled.")
        else:
            user = user_from_dict(result)
        setattr(user, "is_disabled", disabled)
        self.repo.update("users", user.to_dict(), actor=self.user)

        return user

    def delete_user(self, user_id: int) -> None:
        self._require_active()
        result = self.repo.get("users", user_id)
        if result is not None and result["role"] == "admin":
            raise ValidationError("An admin user cannot be deleted.")
        if result is None or result["role"] not in ("patient", "mhwp"):
            raise NotFound("A patient or MHWP with this ID could not be found.")
        self.repo.delete_user_and_records(user_id, actor=self.user)

    def audit_history(self) -> list[dict]:
        """Return saved audit entries, newest first."""
        self._require_active()
        entries = self.repo.get_all(AUDIT_LOG)
        for entry in entries:
            if any(
                not isinstance(entry.get(field), str)
                for field in ("timestamp", "actor", "description")
            ):
                raise DataFileError("The audit log contains an invalid entry.")
        return entries[::-1]

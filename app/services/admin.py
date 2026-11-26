from app.services.base import BaseService
from app.services.auth import Session
from app.storage.repository import Repository
from app.models.user import Patient, MHWP, User, user_from_dict
from app.utils.errors import NotFound, ValidationError


class AdminService(BaseService):
    def __init__(self, repo: Repository, session: Session):
        super().__init__(repo, session)
        self._require_role("admin")

    def list_patients(self) -> list[Patient]:
        self._require_active()
        return sorted(
            [
                user_from_dict(patient)
                for patient in self.repo.find("users", role="patient")
            ],
            key=lambda x: x.last_name,
        )

    def list_mhwps(self) -> list[MHWP]:
        self._require_active()
        return sorted(
            [user_from_dict(mhwp) for mhwp in self.repo.find("users", role="mhwp")],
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
            patient.mhwp_id = mhwp_id
            self.repo.update("users", patient.to_dict())

        return patient

    def edit_user(self, user_id: int, **fields) -> User:
        self._require_active()
        raise NotImplementedError

    def set_disabled(self, user_id: int, disabled: bool) -> User:
        self._require_active()
        raise NotImplementedError

    def delete_user(self, user_id: int) -> None:
        self._require_active()
        result = self.repo.get("users", user_id)
        if result is not None and result["role"] == "admin":
            raise ValidationError("An admin user cannot be deleted.")
        if result is None or result["role"] not in ("patient", "mhwp"):
            raise NotFound("A patient or MHWP with this ID could not be found.")
        self.repo.delete_user_and_records(user_id)

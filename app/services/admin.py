from __future__ import annotations
from app.services import base

# TODO import Patient, MHWP and User from models/user.py


class AdminService(base.BaseService):
    def __init__(self, repo: Repository, session: Session):
        super().__init__(repo, session)

    def list_patients(self) -> list[Patient]:
        raise NotImplementedError

    def list_mhwps(self) -> list[MHWP]:
        raise NotImplementedError

    def allocate(self, patient_id: int, mhwp_id: int) -> Patient:
        raise NotImplementedError

    def edit_user(self, user_id: int, **fields) -> User:
        raise NotImplementedError

    def set_disabled(self, user_id: int, disabled: bool) -> User:
        raise NotImplementedError

    def delete_user(self, user_id: int) -> None:
        raise NotImplementedError

"""Admin features A-a (allocate a patient to an MHWP) and A-d (disable a user) (P2).

A-b and A-c live in services/users.py (P1); the A-e numbers come from
AnalyticsService.admin_summary() (P5). The admin MENU calls all three services.
"""

from typing import List

from app.models.user import MHWP, Patient, User
from app.services.base import BaseService


class AdminService(BaseService):
    """For the administrator only: start each method with self._require_role(Role.ADMIN);
    every write also starts with self._require_active()."""

    def list_patients(self) -> List[Patient]:
        """All patients, by id."""
        raise NotImplementedError("P2: AdminService.list_patients")

    def list_mhwps(self) -> List[MHWP]:
        """All MHWPs, by id."""
        raise NotImplementedError("P2: AdminService.list_mhwps")

    def allocate(self, patient_id: int, mhwp_id: int) -> Patient:
        """A-a: set the patient's mhwp_id (one MHWP per patient) and save.

        NotFound for unknown ids; ValidationError if the first id is not a patient
        or the second is not an MHWP; AlreadyExists if the patient already has this
        MHWP. Moving a patient to a different MHWP is allowed - the menu asks for
        confirmation before calling this.
        """
        raise NotImplementedError("P2: AdminService.allocate (A-a)")

    def set_disabled(self, user_id: int, disabled: bool) -> User:
        """A-d: disable (True) or enable (False) an MHWP or a patient and save.
        A disabled user can still log in, but BaseService._require_active() refuses
        every change they try. Admin accounts cannot be disabled (PermissionDenied)."""
        raise NotImplementedError("P2: AdminService.set_disabled (A-d)")

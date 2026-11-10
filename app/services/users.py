"""Admin features A-b (edit a user's details) and A-c (delete a user) (P1).

A separate file from services/admin.py (P2) on purpose: P1 and P2 both have
admin features, and two people editing one module is what the split avoids.
"""

import logging
from typing import Dict, List, Optional, Tuple

from app.models.user import User, user_from_dict
from app.services.base import BaseService
from app.utils import validators
from app.utils.constants import SPECIALISATION_MAX_LEN, Collection, Role
from app.utils.errors import NotFound, PermissionDenied, ValidationError

log = logging.getLogger(__name__)

# The fields the administrator may change, per role, in the order the menu asks.
EDITABLE_FIELDS = {
    Role.PATIENT: ("first_name", "last_name", "email", "emergency_email"),
    Role.MHWP: ("first_name", "last_name", "email", "specialisation"),
}
ROLE_ORDER = {Role.ADMIN: 0, Role.MHWP: 1, Role.PATIENT: 2}


class UserService(BaseService):
    """A-b and A-c. Every method is for the administrator only. The brief says the
    admin edits and deletes MHWPs and patients, so admin accounts are refused."""

    def list_users(self, role: Optional[str] = None) -> List[User]:
        """All users, or only those with one role: admins, then MHWPs, then patients, each by id."""
        self._require_role(Role.ADMIN)
        records = self.repo.find(Collection.USERS, role=role) if role else self.repo.list(Collection.USERS)
        users = [user_from_dict(record) for record in records]
        return sorted(users, key=lambda user: (ROLE_ORDER.get(user.role, 9), user.id))

    def get_user(self, user_id: int) -> User:
        """The user with this id. Raises NotFound."""
        self._require_role(Role.ADMIN)
        record = self.repo.get(Collection.USERS, user_id)
        if record is None:
            raise NotFound("That user no longer exists.")
        return user_from_dict(record)

    def editable_fields(self, user: User) -> Tuple[str, ...]:
        """The fields edit_user() accepts for this user, in display order."""
        return EDITABLE_FIELDS.get(user.role, ())

    def edit_user(self, user_id: int, **changes) -> User:
        """A-b: change an MHWP's or a patient's details and save them at once.

        changes are field=value pairs from editable_fields(); None means "leave as
        it is". Every value goes through its validator (validators.py, P2).
        Usernames and roles never change. Returns the updated user.
        """
        self._require_active()
        self._require_role(Role.ADMIN)
        user = self._get_manageable(user_id)
        if "username" in changes or "role" in changes:
            raise ValidationError("Usernames and roles cannot be changed.")
        not_allowed = [name for name in changes if name not in self.editable_fields(user)]
        if not_allowed:
            raise ValidationError(f"These details cannot be changed for {user.username}: "
                                  f"{', '.join(not_allowed)}.")
        cleaned = {name: _clean(name, value) for name, value in changes.items() if value is not None}
        if not cleaned:
            return user
        record = user.to_dict()
        record.update(cleaned)
        self.repo.update(Collection.USERS, record)
        log.info("%s edited %s: %s", self.user.username, user.username, ", ".join(sorted(cleaned)))
        return user_from_dict(record)

    def deletion_impact(self, user_id: int) -> Dict[str, int]:
        """What delete_user() would remove, so the menu can say so before it asks.
        Same keys as Repository.delete_user_cascade()."""
        self._require_role(Role.ADMIN)
        user = self._get_manageable(user_id)
        counts = {"appointments": 0, "moods": 0, "journals": 0, "patients_unallocated": 0}
        if user.role == Role.PATIENT:
            counts["appointments"] = len(self.repo.find(Collection.APPOINTMENTS, patient_id=user.id))
            counts["moods"] = len(self.repo.find(Collection.MOODS, patient_id=user.id))
            counts["journals"] = len(self.repo.find(Collection.JOURNALS, patient_id=user.id))
        else:
            counts["appointments"] = len(self.repo.find(Collection.APPOINTMENTS, mhwp_id=user.id))
            counts["patients_unallocated"] = len(
                self.repo.find(Collection.USERS, role=Role.PATIENT, mhwp_id=user.id))
        return counts

    def delete_user(self, user_id: int) -> Dict[str, int]:
        """A-c: delete an MHWP or a patient and everything that belongs to them
        (Repository.delete_user_cascade). The menu asks twice before calling this.
        Returns what was removed."""
        self._require_active()
        self._require_role(Role.ADMIN)
        user = self._get_manageable(user_id)
        counts = self.repo.delete_user_cascade(user.id)
        log.info("%s deleted %s (%s): %s", self.user.username, user.username, user.role, counts)
        return counts

    def _get_manageable(self, user_id: int) -> User:
        """An MHWP or a patient. Admin accounts are refused."""
        user = self.get_user(user_id)
        if user.role not in EDITABLE_FIELDS:
            raise PermissionDenied("Administrator accounts cannot be edited or deleted.")
        return user


def _clean(name: str, value: str) -> str:
    """Run one field through its validator."""
    if name in ("first_name", "last_name"):
        return validators.validate_name(value)
    if name in ("email", "emergency_email"):
        return validators.validate_email(value)
    return validators.validate_text(value, SPECIALISATION_MAX_LEN)

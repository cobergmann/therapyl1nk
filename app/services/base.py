"""BaseService: what every service that acts for a logged-in user shares."""

from app.utils.constants import Role
from app.utils.errors import PermissionDenied

ROLE_NAMES = {Role.ADMIN: "an administrator", Role.MHWP: "an MHWP", Role.PATIENT: "a patient"}


class BaseService:
    """Holds the repository and the session; subclasses add the feature logic.

    Rules every subclass follows (see schema.md):
      - every write starts with self._require_active()
      - raise AppError subclasses with a sentence for the user; never print or input()
      - take and return dataclasses, not raw dicts
    """

    def __init__(self, repo, session):
        self.repo = repo
        self.session = session

    @property
    def user(self):
        """The logged-in user. Read from the session each time, so a refreshed
        profile is seen straight away."""
        return self.session.user

    def _require_active(self) -> None:
        """The first line of every write: a disabled account may not change anything (A-d)."""
        if self.user.is_disabled:
            raise PermissionDenied("Your account is disabled - changes are not allowed. "
                                   "Contact the administrator.")

    def _require_role(self, *roles: str) -> None:
        """Refuse unless the logged-in user has one of these roles."""
        if self.user.role not in roles:
            names = " or ".join(ROLE_NAMES.get(role, role) for role in roles)
            raise PermissionDenied(f"Only {names} can do this.")

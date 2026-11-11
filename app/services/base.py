from __future__ import annotations
from app.utils import errors


class BaseService:
    def __init__(self, repo: Repository, session: Session):
        self.repo = repo
        self.session = session
        self.user = session.user

    def _require_active(self) -> None:
        if self.user.is_disabled:
            raise errors.PermissionDenied(
                "Your account is disabled. Please contact the administrator"
            )

    def _require_role(self, role: str) -> None:
        if self.user.role != role:
            raise errors.PermissionDenied(f"Only a {role} can do this.")

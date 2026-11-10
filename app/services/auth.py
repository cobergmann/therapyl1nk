"""Login and logout (P1)."""

import logging
from dataclasses import dataclass

from app.models.user import User, user_from_dict
from app.utils.constants import Collection
from app.utils.errors import AuthError, NotFound

log = logging.getLogger(__name__)


@dataclass
class Session:
    """Who is logged in. Menus read session.user.role and session.user.is_disabled;
    nothing else lives here."""
    user: User   # actually a Patient, MHWP or Admin


class AuthService:
    def __init__(self, repo):
        self.repo = repo

    def login(self, username: str, password: str) -> Session:
        """Check a username/password pair and start a session.

        The username ignores case and surrounding spaces; the password must match
        exactly (every seeded password is the empty string). Disabled users CAN
        log in - the services refuse their changes. Raises AuthError with the
        same message whether the username or the password was wrong.
        """
        record = self.repo.get_user_by_username(username or "")
        if record is None or (record.get("password") or "") != (password or ""):
            log.info("Failed login for %r", (username or "").strip())
            raise AuthError("Wrong username or password. Please try again.")
        session = Session(user_from_dict(record))
        log.info("%s logged in", session.user.username)
        return session

    def logout(self, session: Session) -> None:
        """End a session. Every change is already saved, so this only writes to the log."""
        log.info("%s logged out", session.user.username)

    def refresh(self, session: Session) -> None:
        """Reload session.user from storage, e.g. after the user edited their profile."""
        record = self.repo.get(Collection.USERS, session.user.id)
        if record is None:
            raise NotFound("Your account no longer exists.")
        session.user = user_from_dict(record)

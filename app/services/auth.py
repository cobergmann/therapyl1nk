"""P1: authenticate users using the repository."""

from __future__ import annotations
from app.models.user import User
from app.storage.repository import Repository

from app.models.user import user_from_dict
from app.utils.errors import AuthError, PermissionDenied
from app.utils.validators import validate_email


class Session:
    """Hold the logged-in user in session.user."""

    def __init__(self, user: User) -> None:
        """Store an Admin, MHWP or Patient as the session user."""
        self.user = user


class AuthService:
    """Check usernames and passwords."""

    def __init__(self, repo: Repository) -> None:
        """Store the repository used to look up users."""
        self.repo = repo

    def login(self, username: str, password: str) -> Session:
        """Return a Session containing the user; raise AuthError for invalid credentials."""
        record = self.repo.get_user_by_username(username)
        if record is None:
            raise AuthError("Wrong username or password. Please try again.")
        user = user_from_dict(record)
        if user.password != password:
            raise AuthError("Wrong username or password. Please try again.")
        return Session(user)

    def register(self, user: User) -> User:
        """Save a new patient or MHWP with the next username in its role."""
        if user.role not in ("patient", "mhwp"):
            raise PermissionDenied("Only patients and MHWPs can register.")
        user.email = validate_email(user.email)
        highest = 0
        for username in self.repo.used_usernames():
            suffix = username.removeprefix(user.role)
            if suffix != username and suffix.isascii() and suffix.isdigit():
                highest = max(highest, int(suffix))
        user.username = user.role + str(highest + 1)
        user.id = self.repo.add("users", user.to_dict(), actor=user)
        return user

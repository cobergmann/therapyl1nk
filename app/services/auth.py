"""P1 skeleton: authenticate users using the repository."""

from __future__ import annotations
from app.models.user import User
from app.storage.repository import Repository


class Session:
    """Hold the logged-in user in session.user."""

    def __init__(self, user: User) -> None:
        """Store an Admin, MHWP or Patient as the session user."""
        raise NotImplementedError


class AuthService:
    """Check usernames and passwords."""

    def __init__(self, repo: Repository) -> None:
        """Store the repository used to look up users."""
        raise NotImplementedError

    def login(self, username: str, password: str) -> Session:
        """Return a Session containing the user; raise AuthError for invalid credentials."""
        raise NotImplementedError

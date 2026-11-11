"""P1 skeleton: authenticate users using the repository."""


class Session:
    """Hold the logged-in user in session.user."""

    def __init__(self, user):
        """Store an Admin, MHWP or Patient as the session user."""
        raise NotImplementedError


class AuthService:
    """Check usernames and passwords."""

    def __init__(self, repo):
        """Store the repository used to look up users."""
        raise NotImplementedError

    def login(self, username, password):
        """Return a Session containing the user; raise AuthError for invalid credentials."""
        raise NotImplementedError

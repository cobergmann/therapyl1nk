from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.services.auth import AuthService, Session
from app.storage.repository import Repository
from app.storage.seed import create_demo_data


class RepoTestCase(unittest.TestCase):
    """Base class for tests with an isolated repository and seed data."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Repository(Path(self.tmp.name))
        create_demo_data(self.repo)
        self.auth = AuthService(self.repo)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def login(self, username: str) -> Session:
        return self.auth.login(username, "")

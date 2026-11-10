"""Shared test helpers.

Every test gets its own Repository in a temporary folder (deleted afterwards),
so tests never touch the real data/ folder or each other. ServiceTestCase also
fills it with the seed data for a fixed date and freezes the clock at 08:00 on
that date, so no test depends on the day it is run.

Progress bar: tests for features nobody has written yet carry @todo("Px").
`python -m unittest discover -s tests -t .` reports them as skipped; deleting
the @todo line is the last step of implementing a feature.
"""

import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest import mock

from app.services.auth import AuthService, Session
from app.storage.repository import Repository
from app.storage.seed import create_seed_data
from app.utils import dates
from app.utils.constants import Collection

TODAY = date(2026, 11, 11)               # a Wednesday
NOW = datetime(2026, 11, 11, 8, 0, 0)    # before the first slot of the day


def todo(owner: str):
    """Mark a test whose feature is not written yet. Delete the line when it is."""
    return unittest.skip(f"not implemented yet ({owner})")


def temp_repo(test: unittest.TestCase) -> Repository:
    """An empty Repository in a temporary folder that is deleted when the test ends."""
    folder = tempfile.TemporaryDirectory()
    test.addCleanup(folder.cleanup)
    return Repository(Path(folder.name))


def freeze_clock(test: unittest.TestCase, now: datetime = NOW) -> None:
    """Make dates.now() and dates.today() return fixed values until the test ends."""
    for name, value in (("now", now), ("today", now.date())):
        patcher = mock.patch.object(dates, name, return_value=value)
        patcher.start()
        test.addCleanup(patcher.stop)


class ServiceTestCase(unittest.TestCase):
    """Base class for service tests: fresh seed data, frozen clock."""

    def setUp(self):
        freeze_clock(self)
        self.repo = temp_repo(self)
        self.data_dir = self.repo.data_dir
        create_seed_data(self.repo, today=TODAY)
        self.auth = AuthService(self.repo)

    def login(self, username: str) -> Session:
        return self.auth.login(username, "")

    def user_id(self, username: str) -> int:
        return self.repo.get_user_by_username(username)["id"]

    def set_disabled(self, username: str, disabled: bool = True) -> None:
        record = self.repo.get_user_by_username(username)
        record["is_disabled"] = disabled
        self.repo.update(Collection.USERS, record)

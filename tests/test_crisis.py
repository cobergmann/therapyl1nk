"""Tests for crisis support on a low mood"""

from pathlib import Path

from tests.base import RepoTestCase
from app.models.mood import MoodEntry
from app.services.email import EmailService
from app.services.patient import PatientService
from app.utils.constants import CRISIS_TEXT


class CrisisTestCase(RepoTestCase):
    def setUp(self):
        super().setUp()
        self.email = EmailService(
            self.repo,
            Path(self.tmp.name) / "config.json",
            Path(self.tmp.name) / "outbox",
        )
        self.patient = PatientService(self.repo, self.login("patient1"), self.email)


class TestCrisisCheck(CrisisTestCase):
    def test_mood_2_returns_crisis_text(self):
        self.assertEqual(self.patient.crisis_check(2), CRISIS_TEXT)

    
    def test_mood_3_returns_none(self):
        self.assertIsNone(self.patient.crisis_check(3))

    
    def test_mhwp_notified(self):
        entry = MoodEntry(self.patient.user.id, "2026-12-05", 2)
        status = self.patient.notify_mhwp_of_crisis(entry)
        self.assertEqual(status, "outbox")
        log = self.repo.get_all("email_log")
        self.assertEqual(log[-1]["to"], "ben.jones@example.com")
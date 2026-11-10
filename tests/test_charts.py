"""P5: the HTML mood chart (cli/charts.py)."""

import tempfile
import unittest
from pathlib import Path

from app.cli.charts import write_html_chart
from app.models.mood import MoodEntry
from app.models.user import Patient
from app.utils.constants import MOOD_COLOURS_HEX
from tests.base import todo


class TestHtmlChart(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out_dir = Path(folder.name) / "exports"
        self.alice = Patient(username="patient1", first_name="Alice", last_name="Smith", id=5)

    @todo("P5")
    def test_writes_a_page_with_an_svg_chart(self):
        moods = [MoodEntry(patient_id=5, date=f"2026-11-0{day}", level=level)
                 for day, level in ((1, 6), (2, 3), (3, 1))]
        path = write_html_chart(self.alice, moods, self.out_dir)
        self.assertEqual(path, self.out_dir / "patient1_mood.html")
        html = path.read_text(encoding="utf-8")
        self.assertIn("<svg", html)
        self.assertIn("Alice Smith", html)
        for level in (6, 3, 1):
            self.assertIn(MOOD_COLOURS_HEX[level], html)

    @todo("P5")
    def test_a_patient_without_moods_still_gets_a_page(self):
        self.assertTrue(write_html_chart(self.alice, [], self.out_dir).exists())

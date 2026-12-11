import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from app.cli import patient_menu
from app.cli.prompts import Back
from app.services.resources import ResourceService
from app.models.resource import Resource
from app.utils.errors import AppError

SAMPLE = [
    {"id": 1, "title": "Body Scan for Sleep", "source": "example.com", "url": "https://example.com/a",
     "minutes": 12, "kind": "audio", "tags": ["sleep", "relaxation"], "description": "Wind down."},
    {"id": 2, "title": "Calm Breathing", "source": "example.com", "url": "https://example.com/b",
     "minutes": 5, "kind": "video", "tags": ["breathing", "anxiety"], "description": "Gentle breathing."},
]


class FakeServices:
    """meditation_search_action only reads s.resources."""

    def __init__(self, resources):
        self.resources = resources


class TestMeditationSearchMenu(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        path = Path(self.tmp.name) / "meditations.json"
        path.write_text(json.dumps(SAMPLE), encoding="utf-8")
        self.services = FakeServices(ResourceService(path))

    def tearDown(self):
        self.tmp.cleanup()

    def run_action(self, typed, services=None):
        """Feed `typed` to input(); return everything printed. "0" raises Back, caught here."""
        output = io.StringIO()
        with mock.patch("builtins.input", side_effect=typed), redirect_stdout(output):
            try:
                patient_menu.meditation_search_action(services or self.services)
            except Back:
                pass
        return output.getvalue()

    def test_unavailable_catalogue_shows_a_message_and_does_not_ask_anything(self):
        printed = self.run_action([], FakeServices(None))
        self.assertIn("unavailable", printed)

    def test_no_match_suggests_keywords_then_quit(self):
        printed = self.run_action(["xyz", "0"])
        self.assertIn("No meditations match 'xyz'", printed)
        self.assertIn("sleep", printed)

    def test_results_are_listed_with_source_and_length(self):
        printed = self.run_action(["sleep", "", "0"])
        self.assertIn("Body Scan for Sleep", printed)
        self.assertIn("example.com", printed)
        self.assertIn("12 min", printed)

    def test_keyword_with_no_letters_shows_the_error_and_asks_again(self):
        printed = self.run_action(["!!!", "0"])
        self.assertIn("letters or numbers", printed)

    def test_choosing_a_result_opens_its_link_in_the_browser(self):
        with mock.patch("app.services.resources.webbrowser.open", return_value=True) as opener:
            printed = self.run_action(["breathing", "1", "y", "0"])
        opener.assert_called_once_with("https://example.com/b")
        self.assertIn("Opened in your browser", printed)

    def test_answering_no_does_not_open_the_browser(self):
        with mock.patch("app.services.resources.webbrowser.open") as opener:
            self.run_action(["breathing", "1", "n", "0"])
        opener.assert_not_called()

    def test_no_browser_shows_the_link_and_keeps_going(self):
        with mock.patch("app.services.resources.webbrowser.open", return_value=False):
            printed = self.run_action(["breathing", "1", "y", "0"])
        self.assertIn("copy this link", printed)

    def test_patient_menu_lists_the_meditation_option(self):
        printed = io.StringIO()
        services = mock.Mock()
        services.patient.user.is_disabled = False
        services.resources = None   # no catalogue: exercises-for-today stays silent
        with mock.patch("builtins.input", side_effect=["0"]), redirect_stdout(printed):
            patient_menu.run(services)
        self.assertIn("Meditation resources", printed.getvalue())

    def test_patient_menu_opens_with_exercises_for_today(self):
        printed = io.StringIO()
        services = mock.Mock()
        services.patient.user.is_disabled = False
        services.patient.list_moods.return_value = []
        services.resources.recommend.return_value = [
            Resource("Calm Breathing", "insighttimer.com", "https://example.com/a", 10, "audio",
                     ["anxiety"], "d", 1)
        ]
        with mock.patch("builtins.input", side_effect=["0"]), redirect_stdout(printed):
            patient_menu.run(services)
        self.assertIn("Exercises for today", printed.getvalue())
        self.assertIn("Calm Breathing", printed.getvalue())

    def test_exercises_for_today_never_block_the_menu(self):
        printed = io.StringIO()
        services = mock.Mock()
        services.patient.user.is_disabled = False
        services.patient.list_moods.return_value = []
        services.resources.recommend.side_effect = AppError("catalogue problem")
        with mock.patch("builtins.input", side_effect=["0"]), redirect_stdout(printed):
            patient_menu.run(services)
        self.assertIn("PATIENT MENU", printed.getvalue())
        self.assertNotIn("Exercises for today", printed.getvalue())

    def test_long_resource_titles_are_shortened_in_result_tables(self):
        title = "A" * 120
        shortened = patient_menu._shorten(title)

        self.assertLessEqual(len(shortened), patient_menu.MAX_TITLE_LENGTH)
        self.assertTrue(shortened.endswith(patient_menu.TRUNCATION_MARK))


if __name__ == "__main__":
    unittest.main()
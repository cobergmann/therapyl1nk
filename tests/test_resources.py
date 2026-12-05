import json
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app.cli import patient_menu
from app.models.mood import MoodEntry
from app.models.resource import Resource
from app.models.user import Patient
from app.services import patient
from app.services.resources import DEFAULT_CATALOG_PATH, ResourceService
from app.utils.errors import AppError, DataFileError, ValidationError


def resource_data(resource_id: int, title: str, tags: list[str],
                  description: str = "", url: str = "https://example.com") -> dict:
    return {
        "id": resource_id,
        "title": title,
        "source": "Example",
        "url": url,
        "minutes": 10,
        "kind": "audio",
        "tags": tags,
        "description": description,
    }


class ResourceServiceTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.catalog = Path(self.tmp.name) / "meditations.json"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write_catalog(self, records: list[dict]) -> ResourceService:
        self.catalog.write_text(json.dumps(records), encoding="utf-8")
        return ResourceService(self.catalog)


class TestResourceLoading(ResourceServiceTestCase):
    def test_missing_catalogue_raises_data_file_error(self):
        with self.assertRaises(DataFileError):
            ResourceService(self.catalog)

    def test_invalid_json_raises_data_file_error(self):
        self.catalog.write_text("{", encoding="utf-8")
        with self.assertRaises(DataFileError):
            ResourceService(self.catalog)

    def test_catalogue_must_be_a_list(self):
        self.catalog.write_text("{}", encoding="utf-8")
        with self.assertRaises(DataFileError):
            ResourceService(self.catalog)

    def test_incomplete_record_raises_data_file_error(self):
        self.catalog.write_text('[{"title": "Missing fields"}]', encoding="utf-8")
        with self.assertRaises(DataFileError):
            ResourceService(self.catalog)

    def test_loads_resources(self):
        service = self.write_catalog([
            resource_data(1, "Calm Breathing", ["calm", "anxiety"])
        ])
        self.assertEqual(len(service._resources), 1)
        self.assertIsInstance(service._resources[0], Resource)


class TestResourceSearch(ResourceServiceTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.service = self.write_catalog([
            resource_data(2, "Sleep Guide", ["sleep"], "A guide for falling asleep."),
            resource_data(1, "Calm Breathing", ["anxiety", "calm"], "Slow breathing."),
            resource_data(3, "Anxiety Relief", ["anxiety"], "A calm practice."),
        ])

    def test_search_rejects_blank_and_punctuation_only_keywords(self):
        for keyword in ("", "   ", "!!!"):
            with self.subTest(keyword=keyword):
                with self.assertRaises(ValidationError):
                    self.service.search(keyword)

    def test_search_rejects_non_string_keyword(self):
        with self.assertRaises(ValidationError):
            self.service.search(None)

    def test_ranks_by_title_tag_and_description_matches(self):
        results = self.service.search("calm")
        self.assertEqual([resource.title for resource in results],
                         ["Calm Breathing", "Anxiety Relief"])

        results = self.service.search("sleep anxiety")
        self.assertTrue(results)

    def test_no_match_returns_empty_list(self):
        self.assertEqual(self.service.search("meditation-nothing"), [])

    def test_multi_word_search_prefers_resources_matching_every_word(self):
        service = self.write_catalog([
            resource_data(1, "General Anxiety", ["anxiety"], "A calming sleep practice."),
            resource_data(2, "Anxiety Sleep Practice", ["anxiety", "sleep"], "A focused practice."),
        ])

        results = service.search("anxiety sleep")

        self.assertEqual([resource.title for resource in results],
                         ["Anxiety Sleep Practice", "General Anxiety"])

    def test_search_matches_word_prefixes_not_text_fragments(self):
        service = self.write_catalog([
            resource_data(1, "Breathing", ["calm"], "A gentle practice."),
            resource_data(2, "Something Else", ["wellbeing"], "No related text."),
        ])

        self.assertEqual([resource.title for resource in service.search("breath")],
                         ["Breathing"])
        self.assertEqual(service.search("thing"), [])


class TestPatientResourceMenu(unittest.TestCase):
    def test_patient_can_find_and_open_catalogue_entry(self):
        service = ResourceService(DEFAULT_CATALOG_PATH)
        services = SimpleNamespace(
            patient=SimpleNamespace(user=SimpleNamespace(is_disabled=False, conditions=[]), list_moods=lambda days: []),
            resources=service,
        )
        output = io.StringIO()

        with (
            patch("builtins.input", side_effect=["6", "transformational", "1", "y", "0"]),
            patch("app.services.resources.webbrowser.open", return_value=True) as browser,
            redirect_stdout(output),
        ):
            patient_menu.run(services)

        self.assertIn("Meditation resources", output.getvalue())
        self.assertIn("Let Go Of Eating Disorder Behaviors", output.getvalue())
        browser.assert_called_once_with(
            "https://insighttimer.com/katenoel/guided-meditations/"
            "let-go-of-eating-disorder-behaviors-transformational-behaviors-practice-for-bingeing-anorexia-bulimia-addiction-plus-more"
        )


class TestResourceOpen(ResourceServiceTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.service = self.write_catalog([])

    def test_opens_http_resource(self):
        resource = Resource("Guide", "Example", "https://example.com/guide", 10,
                            "audio", ["calm"])
        with patch("app.services.resources.webbrowser.open", return_value=True) as browser:
            self.service.open(resource)
        browser.assert_called_once_with(resource.url)

    def test_rejects_invalid_url(self):
        resource = Resource("Guide", "Example", "ftp://example.com/guide", 10,
                            "audio", ["calm"])
        with self.assertRaises(ValidationError):
            self.service.open(resource)

    def test_failed_browser_launch_reports_manual_link(self):
        resource = Resource("Guide", "Example", "http://example.com/guide", 10,
                            "audio", ["calm"])
        with patch("app.services.resources.webbrowser.open", return_value=False):
            with self.assertRaises(AppError) as caught:
                self.service.open(resource)
        self.assertIn(resource.url, str(caught.exception))


class TestResourceRecommendations(ResourceServiceTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.service = self.write_catalog([
            resource_data(3, "Calm Breathing", ["anxiety", "calm"]),
            resource_data(1, "Depression Support", ["depression", "low mood"]),
            resource_data(2, "Sleep Body Scan", ["sleep", "insomnia"]),
            resource_data(4, "Happy Habits", ["happiness", "high mood"]),
            resource_data(5, "General Notes", ["wellbeing"]),
        ])
        self.patient = Patient("patient1", "Alex", "Smith", "alex@example.com",
                               conditions=["Anxiety", "Insomnia"], user_id=1)

    def test_recommends_by_conditions_and_low_moods(self):
        moods = [
            MoodEntry(1, "2026-11-29", 2),
            MoodEntry(1, "2026-11-30", 1),
        ]
        recommended = self.service.recommend(self.patient, moods)
        self.assertGreaterEqual(len(recommended), 1)
        self.assertLessEqual(len(recommended), 3)
        titles = [resource.title for resource in recommended]
        self.assertIn("Calm Breathing", titles)
        self.assertIn("Sleep Body Scan", titles)

    def test_recommends_by_high_moods(self):
        recommended = self.service.recommend(
            Patient("patient2", "Sam", "Jones", "sam@example.com"),
            [MoodEntry(2, "2026-11-30", 6)],
        )
        self.assertEqual([resource.title for resource in recommended], ["Happy Habits"])

    def test_returns_empty_list_when_nothing_matches(self):
        recommended = self.service.recommend(
            Patient("patient3", "Jo", "Brown", "jo@example.com"),
            [],
        )
        self.assertEqual(recommended, [])

    def test_falls_back_to_general_exercises_when_no_personalized_match_exists(self):
        service = self.write_catalog([
            resource_data(1, "Gentle Breathing", ["breathing", "relaxation"]),
            resource_data(2, "Mindful Pause", ["mindfulness"]),
        ])

        recommended = service.recommend(
            Patient("patient3", "Jo", "Brown", "jo@example.com"),
            [],
        )

        self.assertEqual([resource.title for resource in recommended],
                         ["Gentle Breathing", "Mindful Pause"])

    def test_more_matching_tags_rank_higher(self):
        # Depression Support carries 2 wanted tags (low mood, depression); Calm Breathing only 1.
        patient = Patient("p4", "Al", "Lee", "al@example.com", conditions=["Anxiety"], user_id=4)
        recommended = self.service.recommend(patient, [MoodEntry(4, "2026-11-30", 1)])
        self.assertEqual([r.title for r in recommended], ["Depression Support", "Calm Breathing"])

    def test_mood_average_decides_not_latest_entry(self):
        # Levels 1, 6, 6 average 4.33: neither low nor high, so no mood tags are wanted.
        moods = [MoodEntry(5, "2026-11-28", 1), MoodEntry(5, "2026-11-29", 6), MoodEntry(5, "2026-11-30", 6)]
        recommended = self.service.recommend(Patient("p5", "Bo", "Kim", "bo@example.com"), moods)
        self.assertEqual(recommended, [])

    def test_returns_at_most_three(self):
        service = self.write_catalog([resource_data(i, f"R{i}", ["anxiety"]) for i in range(1, 7)])
        patient = Patient("p6", "Cy", "Fox", "cy@example.com", conditions=["Anxiety"], user_id=6)
        self.assertEqual(len(service.recommend(patient, [])), 3)


if __name__ == "__main__":
    unittest.main()

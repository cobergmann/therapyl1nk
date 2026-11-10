"""P3: P-d meditation and relaxation resources (services/resources.py)."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from app.models.resource import Resource
from app.services.resources import ResourceService
from app.utils.constants import MEDITATIONS_FILE, RESOURCE_TAGS
from tests.base import todo

CATALOGUE = [
    {"id": 1, "title": "Body Scan for Sleep", "source": "freemindfulness.org",
     "url": "https://www.freemindfulness.org/download", "minutes": 12, "kind": "audio",
     "tags": ["sleep", "body-scan"], "description": "A guided body scan to help with getting to sleep."},
    {"id": 2, "title": "Breathing Space", "source": "freemindfulness.org",
     "url": "https://www.freemindfulness.org/download", "minutes": 3, "kind": "audio",
     "tags": ["breathing", "stress"], "description": "A three-minute pause for stressful moments."},
    {"id": 3, "title": "Deep Sleep Relaxation", "source": "insighttimer.com",
     "url": "https://insighttimer.com/guided-meditations", "minutes": 20, "kind": "audio",
     "tags": ["sleep", "relaxation"], "description": "Relax the body and drift off to sleep."},
]


class TestResourceService(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "meditations.json"
        path.write_text(json.dumps(CATALOGUE), encoding="utf-8")
        self.resources = ResourceService(path)

    @todo("P3")
    def test_all(self):
        everything = self.resources.all()
        self.assertEqual([r.id for r in everything], [1, 2, 3])
        self.assertIsInstance(everything[0], Resource)

    @todo("P3")
    def test_search_matches_title_tags_and_description_ignoring_case(self):
        self.assertEqual([r.id for r in self.resources.search("SLEEP")], [1, 3])   # tie: title A-Z
        self.assertEqual([r.id for r in self.resources.search("stressful")], [2])

    @todo("P3")
    def test_more_matching_words_rank_first(self):
        self.assertEqual([r.id for r in self.resources.search("sleep relaxation")], [3, 1])

    @todo("P3")
    def test_no_match_is_an_empty_list(self):
        self.assertEqual(self.resources.search("xyz"), [])

    @todo("P3")
    def test_open_uses_the_web_browser(self):
        with mock.patch("webbrowser.open", return_value=True) as browser:
            self.assertTrue(self.resources.open(self.resources.all()[0]))
        browser.assert_called_once_with("https://www.freemindfulness.org/download")


class TestShippedCatalogue(unittest.TestCase):
    @todo("P3")
    def test_the_catalogue_is_complete_and_uses_the_closed_tag_list(self):
        with open(MEDITATIONS_FILE, encoding="utf-8") as file:
            items = json.load(file)
        self.assertGreaterEqual(len(items), 10)
        self.assertEqual(len({item["id"] for item in items}), len(items))
        for item in items:
            resource = Resource.from_dict(item)
            self.assertTrue(resource.url.startswith("https://"))
            self.assertTrue(set(resource.tags) <= set(RESOURCE_TAGS))

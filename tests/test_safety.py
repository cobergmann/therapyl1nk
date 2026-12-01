"""Tests for the Safety Plan service"""

from tests.base import RepoTestCase
from app.services.safety import SafetyService
from app.utils.errors import ValidationError


class SafetyTestCase(RepoTestCase):
    def setUp(self):
        super().setUp()
        self.safety = SafetyService(self.repo, self.login("patient1"))


class TestSaving(SafetyTestCase):
    def test_new_patient_has_no_plan(self):
        self.assertIsNone(self.safety.get_plan())

    def test_saved_plan_can_be_read_back(self):
        self.safety.save_plan({"warning_signs": ["I can't sleep"]})
        plan = self.safety.get_plan()
        self.assertEqual(plan.steps, {"warning_signs": ["I can't sleep"]})

    def test_unknown_step_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.safety.save_plan({"unknown_step": ["unknown"]})

    def test_blank_items_are_removed(self):
        self.safety.save_plan({"warning_signs": ["I can't sleep", "  ", ""]})
        plan = self.safety.get_plan()
        self.assertEqual(plan.steps, {"warning_signs": ["I can't sleep"]})

    def test_item_over_max_length_is_rejected(self):
        long_item = "x" * 201
        with self.assertRaises(ValidationError):
            self.safety.save_plan({"warning_signs": [long_item]})

    def test_second_save_overwrites_first(self):
        self.safety.save_plan({"warning_signs": ["I can't sleep"]})
        self.safety.save_plan({"warning_signs": ["I can't eat"]})
        plan = self.safety.get_plan()
        self.assertEqual(plan.steps, {"warning_signs": ["I can't eat"]})
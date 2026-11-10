"""P2: data integrity rules (utils/validators.py)."""

import unittest

from app.utils import validators as v
from app.utils.errors import ValidationError
from tests.base import todo


class TestNames(unittest.TestCase):
    @todo("P2")
    def test_realistic_names_pass_and_are_stripped(self):
        for name in ("Alice", "Mary-Jane", "O'Neill", "Chloé", "Jean Paul", "Al"):
            self.assertEqual(v.validate_name(f"  {name}  "), name)

    @todo("P2")
    def test_infeasible_names_fail(self):
        for bad in ("", "   ", "A", "R2D2", "Bob!", "x" * 41, "--", "<script>"):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                v.validate_name(bad)


class TestEmails(unittest.TestCase):
    @todo("P2")
    def test_valid_emails_are_cleaned(self):
        self.assertEqual(v.validate_email("  Alice.Smith@Example.COM "), "alice.smith@example.com")
        self.assertEqual(v.validate_email("a+tag@mail.co.uk"), "a+tag@mail.co.uk")

    @todo("P2")
    def test_invalid_emails_fail(self):
        for bad in ("", "alice", "alice@", "@example.com", "alice@example", "a b@example.com",
                    "alice@@example.com"):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                v.validate_email(bad)


class TestMoodLevels(unittest.TestCase):
    @todo("P2")
    def test_levels_1_to_6_pass(self):
        for level in range(1, 7):
            self.assertEqual(v.validate_mood_level(level), level)
            self.assertEqual(v.validate_mood_level(str(level)), level)

    @todo("P2")
    def test_anything_else_fails(self):
        for bad in (0, 7, "0", "seven", "3.5", "", None):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                v.validate_mood_level(bad)


class TestConditions(unittest.TestCase):
    @todo("P2")
    def test_names_from_the_list_pass(self):
        self.assertEqual(v.validate_conditions(["Anxiety", "Insomnia"]), ["Anxiety", "Insomnia"])
        self.assertEqual(v.validate_conditions(["Stress", "Stress"]), ["Stress"])
        self.assertEqual(v.validate_conditions([]), [])

    @todo("P2")
    def test_made_up_conditions_fail(self):
        with self.assertRaises(ValidationError):
            v.validate_conditions(["Anxiety", "Sadness"])


class TestText(unittest.TestCase):
    @todo("P2")
    def test_text_is_stripped_and_may_be_empty(self):
        self.assertEqual(v.validate_text("  hi  ", 10), "hi")
        self.assertEqual(v.validate_text("", 10), "")

    @todo("P2")
    def test_too_long_fails(self):
        with self.assertRaises(ValidationError):
            v.validate_text("x" * 11, 10)

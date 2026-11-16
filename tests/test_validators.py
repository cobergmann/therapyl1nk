"""P2: input validation."""

import unittest
from app.utils.errors import ValidationError
from app.utils.validators import validate_name


class TestValidateName(unittest.TestCase):

    def test_a_valid_name_is_returned_unchanged(self):
        self.assertEqual(validate_name("Conrad"), "Conrad")

    def test_names_with_punctuation_are_accepted(self):
        self.assertEqual(validate_name("C'önrad von-der-Aal"), "C'önrad von-der-Aal")

    def test_surrounding_whitespace_is_trimmed(self):
        self.assertEqual(validate_name("  Conrad    "), "Conrad")

    def test_an_empty_name_is_rejected(self):
        self.assertRaises(ValidationError, validate_name, "")

    def test_a_name_without_letters_is_rejected(self):
        self.assertRaises(ValidationError, validate_name, "'- ")

    def test_names_with_invalid_characters_are_rejected(self):
        for bad in ["Conrad...", "C0nRad", "Co\nrad", "🚀"]:
            with self.subTest(name=bad):
                self.assertRaises(ValidationError, validate_name, bad)


if __name__ == "__main__":
    unittest.main()

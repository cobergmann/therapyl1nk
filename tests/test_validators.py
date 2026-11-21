"""P2: input validation."""

import unittest
from datetime import date

from app.utils.errors import ValidationError
from app.utils.validators import (
    validate_name,
    validate_email,
    validate_mood_level,
    validate_conditions,
    validate_text,
    validate_int,
    validate_date,
)


class TestValidateName(unittest.TestCase):

    def test_a_valid_name_is_returned_unchanged(self):
        self.assertEqual(validate_name("Conrad"), "Conrad")

    def test_names_with_punctuation_are_accepted(self):
        self.assertEqual(validate_name("C'önrad von-der-Aal"), "C'önrad von-der-Aal")

    def test_a_valid_name_is_stripped(self):
        self.assertEqual(validate_name("  Conrad    "), "Conrad")

    def test_an_empty_name_is_rejected(self):
        self.assertRaises(ValidationError, validate_name, "")

    def test_a_name_without_letters_is_rejected(self):
        self.assertRaises(ValidationError, validate_name, "'- ")

    def test_names_with_invalid_characters_are_rejected(self):
        for bad in ["Conrad...", "C0nRad", "Co\nrad", "🚀"]:
            with self.subTest(name=bad):
                self.assertRaises(ValidationError, validate_name, bad)


class TestValidateEmail(unittest.TestCase):

    def test_a_valid_email_is_returned_unchanged(self):
        self.assertEqual(validate_email("conrad@mail.com"), "conrad@mail.com")

    def test_a_valid_email_is_trimmed(self):
        self.assertEqual(validate_email("   Conrad@Mail.com   "), "conrad@mail.com")

    def test_an_empty_email_is_rejected(self):
        self.assertRaises(ValidationError, validate_email, "")

    def test_an_email_without_single_at_sign_is_rejected(self):
        self.assertRaises(ValidationError, validate_email, "conrad@test@mail.com")

    def test_an_email_without_three_components_is_rejected(self):
        for bad in ["a.com", "john@mail", "a.b.com"]:
            with self.subTest(name=bad):
                self.assertRaises(ValidationError, validate_email, bad)

    def test_a_long_local_part_is_rejected(self):
        self.assertRaises(
            ValidationError,
            validate_email,
            f"{'c'*65}@mail.com",
        )

    def test_a_local_part_with_invalid_punctuation_is_rejected(self):
        for bad in [".a@mail.com", "a....b@mail.com", "a.@mail.com"]:
            with self.subTest(name=bad):
                self.assertRaises(ValidationError, validate_email, bad)

    def test_a_local_part_with_invalid_characters_is_rejected(self):
        for bad in [
            "a b@mail.com",
            "(a)@mail.com",
            "[a>@mail.com",
            "a;@mail.com",
            "a'b@mail.com",
            "a\n@mail.com",
        ]:
            with self.subTest(name=bad):
                self.assertRaises(ValidationError, validate_email, bad)

    def test_complex_valid_emails_are_accepted(self):
        for good in ["a.b+tag_1-x@sub.mail.co.uk", "first.last@example.org", "x@y.io"]:
            with self.subTest(name=good):
                self.assertEqual(validate_email(good), good)


class TestValidateMoodLevel(unittest.TestCase):

    def test_a_valid_mood_is_returned_as_int(self):
        self.assertEqual(validate_mood_level("3"), 3)

    def test_a_valid_mood_is_stripped(self):
        self.assertEqual(validate_mood_level("   2   "), 2)

    def test_an_empty_mood_is_rejected(self):
        self.assertRaises(ValidationError, validate_mood_level, "")

    def test_mood_level_out_of_range_is_rejected(self):
        for bad in ["0", "-1", "7", "200"]:
            with self.subTest(name=bad):
                self.assertRaises(ValidationError, validate_mood_level, bad)

    def test_mood_level_as_float_is_rejected(self):
        self.assertRaises(ValidationError, validate_mood_level, "2.9")


class TestValidateConditions(unittest.TestCase):

    def test_a_valid_list_is_returned_unchanged(self):
        self.assertEqual(
            validate_conditions(["Anxiety", "Depression", "PTSD", "OCD"]),
            ["Anxiety", "Depression", "PTSD", "OCD"],
        )

    def test_a_valid_list_is_returned_in_canonical_case(self):
        self.assertEqual(
            validate_conditions(
                ["anxiety", "dePression", "PTSd", "STRESS", "EatinG DISorder"]
            ),
            ["Anxiety", "Depression", "PTSD", "Stress", "Eating disorder"],
        )

    def test_a_valid_condition_is_stripped(self):
        self.assertEqual(
            validate_conditions([" Stress  ", "Phobia   "]), ["Stress", "Phobia"]
        )

    def test_a_valid_condition_is_not_duplicated(self):
        self.assertEqual(
            validate_conditions(["Stress", "  streSs", "STRESS", "anxiety"]),
            ["Stress", "Anxiety"],
        )

    def test_an_empty_list_is_rejected(self):
        self.assertRaises(ValidationError, validate_conditions, [])

    def test_a_list_with_empty_values_is_rejected(self):
        self.assertRaises(ValidationError, validate_conditions, ["", ""])

    def test_an_invalid_list_is_rejected(self):
        for bad in [
            ["Apple", "Bee", "Mustard"],
            ["Insomnia", "Stress", "Phobia", "Bread"],
        ]:
            with self.subTest(name=bad):
                self.assertRaises(ValidationError, validate_conditions, bad)


class TestValidateText(unittest.TestCase):

    def test_a_valid_text_is_returned_unchanged(self):
        self.assertEqual(
            validate_text("This is a valid text", 100), "This is a valid text"
        )

    def test_a_long_string_is_rejected(self):
        self.assertRaises(ValidationError, validate_text, "This text is too long", 1)

    def test_an_empty_text_passes_through(self):
        self.assertEqual(validate_text("", 200), "")

    def test_a_valid_text_is_stripped_before_measuring(self):
        self.assertEqual(
            validate_text(
                "  This string has 53 characters and a lot of whitespace    ", 53
            ),
            "This string has 53 characters and a lot of whitespace",
        )

    def test_negative_max_len_is_rejected(self):
        self.assertRaises(ValidationError, validate_text, "some text", -1)


class TestValidateInt(unittest.TestCase):

    def test_a_valid_integer_is_returned_unchanged(self):
        self.assertEqual(validate_int("1", 1, 1), 1)

    def test_without_range_a_valid_integer_is_returned_unchanged(self):
        self.assertEqual(validate_int("120"), 120)

    def test_an_integer_out_of_range_is_rejected(self):
        self.assertRaises(ValidationError, validate_int, "1", -3, 0)

    def test_a_non_integer_is_rejected(self):
        self.assertRaises(ValidationError, validate_int, "4.6")

    def test_None_is_rejected(self):
        self.assertRaises(ValidationError, validate_int, None)

    def test_zero_bounds_are_reported_as_a_range(self):
        with self.assertRaises(ValidationError) as ctx:
            validate_int("1", 0, 0)
        self.assertIn("between 0 and 0", str(ctx.exception))

    def test_upper_bound_of_zero_does_not_mention_none(self):
        with self.assertRaises(ValidationError) as ctx:
            validate_int("1", None, 0)
        self.assertNotIn("None", str(ctx.exception))


class TestValidateDate(unittest.TestCase):

    def test_a_valid_date_is_returned_as_date(self):
        self.assertEqual(validate_date("1999-12-31"), date(1999, 12, 31))

    def test_invalid_dates_are_rejected(self):
        for bad in ["31-12-1999", "2020-13-01", "2026-02-30"]:
            with self.subTest(name=bad):
                self.assertRaises(ValidationError, validate_date, bad)


if __name__ == "__main__":
    unittest.main()

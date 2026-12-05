"""P2: prompts that collect input from the user.

DISCLAIMER: Some of the contents of this file have been written with the assistance of AI.
"""

import io
import unittest
from unittest.mock import patch
from datetime import date

from app.cli.prompts import (
    Back,
    ask,
    ask_choice,
    ask_email,
    ask_int,
    ask_multi_choice,
    ask_multiline,
    ask_text,
    ask_date,
    ask_yes_no,
    print_menu,
    show_table,
)


class PromptTestCase(unittest.TestCase):
    """Capture whatever the prompts print, and expose it as self.output."""

    def setUp(self) -> None:
        patcher = patch("sys.stdout", new_callable=io.StringIO)
        self.stdout = patcher.start()
        self.addCleanup(patcher.stop)

    @property
    def output(self) -> str:
        return self.stdout.getvalue()


class TestAsk(PromptTestCase):

    @patch("builtins.input", side_effect=[""])
    def test_an_optional_prompt_is_skipped(self, _):
        self.assertIsNone(ask("Optional: ", optional=True))

    @patch("builtins.input", side_effect=["0"])
    def test_zero_goes_back(self, _):
        self.assertRaises(Back, ask, "Ask me anything: ")

    @patch("builtins.input", side_effect=[" ", " ", "I did it"])
    def test_ask_until_populated(self, mock_input):
        self.assertEqual(ask("Answer me: "), "I did it")
        self.assertEqual(mock_input.call_count, 3)

    @patch("builtins.input", side_effect=[" ", "I did it"])
    def test_a_blank_answer_is_reported_to_the_user(self, _):
        ask("Answer me: ")
        self.assertIn("[!]", self.output)


class TestAskText(PromptTestCase):

    @patch("builtins.input", side_effect=["    This is valid text   "])
    def test_a_valid_text_is_returned_trimmed(self, _):
        self.assertEqual(ask_text("Text: "), "This is valid text")

    @patch("builtins.input", side_effect=["abc", "ab", "A"])
    def test_an_invalid_text_reprompts(self, mock_input):
        self.assertEqual(ask_text("Text: ", max_len=1), "A")
        self.assertEqual(mock_input.call_count, 3)

    @patch("builtins.input", side_effect=["abc", "A"])
    def test_an_invalid_text_is_reported_to_the_user(self, _):
        ask_text("Text: ", max_len=1)
        self.assertIn("[!]", self.output)

    @patch("builtins.input", side_effect=[""])
    def test_an_optional_text_is_skipped(self, _):
        self.assertIsNone(ask_text("Notes: ", optional=True))


class TestAskEmail(PromptTestCase):

    @patch("builtins.input", side_effect=["    TEST@maIl.Com   "])
    def test_a_valid_email_is_returned_trimmed_and_lower(self, _):
        self.assertEqual(ask_email("Email: "), "test@mail.com")

    @patch("builtins.input", side_effect=["not an email", "a@mail.com"])
    def test_an_invalid_email_reprompts(self, mock_input):
        self.assertEqual(ask_email("Email: "), "a@mail.com")
        self.assertEqual(mock_input.call_count, 2)

    @patch("builtins.input", side_effect=[""])
    def test_an_optional_email_is_skipped(self, _):
        self.assertIsNone(ask_email("Emergency contact: ", optional=True))


class TestAskInt(PromptTestCase):

    @patch("builtins.input", side_effect=["3"])
    def test_a_valid_int_is_returned(self, _):
        self.assertEqual(ask_int("Int: ", 1, 3), 3)

    @patch("builtins.input", side_effect=["a", "4.5", "1"])
    def test_an_invalid_integer_reprompts(self, mock_input):
        self.assertEqual(ask_int("Int: ", 1, 3), 1)
        self.assertEqual(mock_input.call_count, 3)

    @patch("builtins.input", side_effect=["4", "-1", "1"])
    def test_an_integer_out_of_range_reprompts(self, mock_input):
        self.assertEqual(ask_int("Int: ", 1, 3), 1)
        self.assertEqual(mock_input.call_count, 3)

    @patch("builtins.input", side_effect=["0"])
    def test_zero_goes_back_when_it_is_outside_the_range(self, _):
        self.assertRaises(Back, ask_int, "Int: ", 1, 3)

    @patch("builtins.input", side_effect=["0"])
    def test_zero_is_a_value_when_the_range_includes_it(self, _):
        self.assertEqual(ask_int("Int: ", 0, 3), 0)

    @patch("builtins.input", side_effect=["1"])
    def test_both_bounds_are_inclusive(self, _):
        self.assertEqual(ask_int("Int: ", 1, 1), 1)

    @patch("builtins.input", side_effect=[""])
    def test_an_optional_integer_is_skipped(self, _):
        self.assertIsNone(ask_int("Int: ", 1, 3, optional=True))


class TestAskChoice(PromptTestCase):

    OPTIONS = ["Option 1", "Option 2", "Option 3", "Option 4"]

    @patch("builtins.input", side_effect=["1"])
    def test_the_first_choice_is_returned_zero_indexed(self, _):
        self.assertEqual(ask_choice("Choose option: ", self.OPTIONS), 0)

    @patch("builtins.input", side_effect=["4"])
    def test_the_last_choice_is_returned_zero_indexed(self, _):
        self.assertEqual(ask_choice("Choose option: ", self.OPTIONS), 3)

    @patch("builtins.input", side_effect=["5", "2"])
    def test_a_choice_out_of_range_reprompts(self, mock_input):
        self.assertEqual(ask_choice("Choose option: ", self.OPTIONS), 1)
        self.assertEqual(mock_input.call_count, 2)

    @patch("builtins.input", side_effect=["0"])
    def test_zero_goes_back(self, _):
        self.assertRaises(Back, ask_choice, "Choose option: ", self.OPTIONS)

    @patch("builtins.input", side_effect=["1"])
    def test_the_options_are_numbered_from_one(self, _):
        ask_choice("Choose option: ", self.OPTIONS)
        self.assertIn("1 Option 1", self.output)
        self.assertIn("4 Option 4", self.output)

    @patch("builtins.input", side_effect=[])
    def test_an_empty_option_list_goes_back(self, _):
        self.assertRaises(Back, ask_choice, "Choose option: ", [])


class TestAskMultiChoice(PromptTestCase):

    OPTIONS = ["Option 1", "Option 2", "Option 3", "Option 4"]

    @patch("builtins.input", side_effect=["1, 2, 4"])
    def test_comma_separated_choices_are_returned_zero_indexed(self, _):
        self.assertEqual(ask_multi_choice("Choose: ", self.OPTIONS), [0, 1, 3])

    @patch("builtins.input", side_effect=["1 2 4"])
    def test_space_separated_choices_are_accepted(self, _):
        self.assertEqual(ask_multi_choice("Choose: ", self.OPTIONS), [0, 1, 3])

    @patch("builtins.input", side_effect=["4, 1, 1"])
    def test_repeated_choices_are_deduplicated_and_sorted(self, _):
        self.assertEqual(ask_multi_choice("Choose: ", self.OPTIONS), [0, 3])

    @patch("builtins.input", side_effect=["5", "2"])
    def test_a_choice_out_of_range_reprompts(self, mock_input):
        self.assertEqual(ask_multi_choice("Choose: ", self.OPTIONS), [1])
        self.assertEqual(mock_input.call_count, 2)

    @patch("builtins.input", side_effect=["abc", ",,,", "  ,    ,", "2"])
    def test_an_answer_without_numbers_reprompts(self, mock_input):
        self.assertEqual(ask_multi_choice("Choose: ", self.OPTIONS), [1])
        self.assertEqual(mock_input.call_count, 4)

    @patch("builtins.input", side_effect=["1, banana, 3", "2"])
    def test_an_answer_with_a_non_numeric_part_reprompts(self, mock_input):
        self.assertEqual(ask_multi_choice("Choose: ", self.OPTIONS), [1])
        self.assertEqual(mock_input.call_count, 2)

    @patch("builtins.input", side_effect=[])
    def test_an_empty_option_list_goes_back(self, _):
        self.assertRaises(Back, ask_multi_choice, "Choose: ", [])


class TestAskYesNo(PromptTestCase):

    def test_affirmative_answers_are_accepted(self):
        for answer in ["y", "Y", "yes", "YES", " yes "]:
            with self.subTest(answer=answer):
                with patch("builtins.input", side_effect=[answer]):
                    self.assertIs(ask_yes_no("y/N: "), True)

    def test_negative_answers_are_accepted(self):
        for answer in ["n", "N", "no", "NO", " no "]:
            with self.subTest(answer=answer):
                with patch("builtins.input", side_effect=[answer]):
                    self.assertIs(ask_yes_no("y/N: ", default=True), False)

    @patch("builtins.input", side_effect=["0"])
    def test_zero_goes_back(self, _):
        self.assertRaises(Back, ask_yes_no, "y/N: ")

    @patch("builtins.input", side_effect=[" d", "a ", "n"])
    def test_ask_until_populated(self, mock_input):
        self.assertIs(ask_yes_no("Was it you: "), False)
        self.assertEqual(mock_input.call_count, 3)

    @patch("builtins.input", side_effect=[""])
    def test_a_blank_answer_takes_a_false_default(self, _):
        self.assertIs(ask_yes_no("y/N: ", default=False), False)

    @patch("builtins.input", side_effect=[""])
    def test_a_blank_answer_takes_a_true_default(self, _):
        self.assertIs(ask_yes_no("Y/n: ", default=True), True)


class TestAskMultiline(PromptTestCase):

    @patch(
        "builtins.input",
        side_effect=["Is this the real life?", "Is this just fantasy?", ""],
    )
    def test_a_valid_multiline_is_returned(self, _):
        self.assertEqual(
            ask_multiline("Dear Diary: "),
            "Is this the real life?\nIs this just fantasy?",
        )

    @patch("builtins.input", side_effect=[""])
    def test_empty_goes_back(self, _):
        self.assertRaises(Back, ask_multiline, "Leave empty to cancel: ")


class TestShowTable(PromptTestCase):

    def test_columns_are_padded_to_the_widest_cell(self):
        show_table(["ID", "Name"], [[1, "Alice"], [22, "Bo"]])
        lines = self.output.splitlines()
        self.assertEqual(lines[0], "ID  Name ")
        self.assertEqual(lines[1], "--  -----")
        self.assertEqual(lines[2], "1   Alice")
        self.assertEqual(lines[3], "22  Bo   ")

    def test_a_header_wider_than_its_cells_sets_the_width(self):
        show_table(["Specialisation"], [["CBT"]])
        lines = self.output.splitlines()
        self.assertEqual(lines[1], "-" * len("Specialisation"))
        self.assertEqual(lines[2], "CBT".ljust(len("Specialisation")))

    def test_a_missing_value_is_left_blank(self):
        show_table(["ID", "MHWP"], [[1, None]])
        self.assertNotIn("None", self.output)

    def test_no_rows_shows_a_message_instead_of_a_table(self):
        show_table(["ID", "Name"], [])
        self.assertIn("[i]", self.output)
        self.assertNotIn("ID", self.output)


class TestPrintMenu(PromptTestCase):

    def test_the_title_and_every_option_are_printed(self):
        print_menu("Admin menu", {1: "Allocate patient", 0: "Back"})
        lines = self.output.splitlines()
        self.assertEqual(lines[0], "Admin menu")
        self.assertIn("1 Allocate patient", lines[1])
        self.assertIn("0 Back", lines[2])

    def test_the_keys_of_the_dictionary_are_used_as_shown(self):
        print_menu("Menu", {7: "Seventh"})
        self.assertIn("7 Seventh", self.output)


class TestAskDate(PromptTestCase):

    @patch("builtins.input", side_effect=["2026-11-26"])
    def test_a_valid_date_is_returned_as_date(self, _):
        self.assertEqual(ask_date("Date: "), date(2026, 11, 26))

    @patch(
        "builtins.input", side_effect=["26. November 2026", "26.11.2026", "2026-11-26"]
    )
    def test_an_invalid_text_reprompts(self, mock_input):
        self.assertEqual(ask_date("Date: "), date(2026, 11, 26))
        self.assertEqual(mock_input.call_count, 3)


if __name__ == "__main__":
    unittest.main()

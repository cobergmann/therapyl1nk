"""Tests for prompts.menu_loop, the shared numbered-menu loop."""

import io
import unittest
from contextlib import redirect_stdout
from unittest import mock

from app.cli.prompts import Back, menu_loop
from app.utils.errors import ValidationError


class TestMenuLoop(unittest.TestCase):
    def run_menu(self, actions, inputs, *args, **kwargs):
        printed = io.StringIO()
        with mock.patch("builtins.input", side_effect=inputs), redirect_stdout(printed):
            menu_loop("TEST MENU", actions, *args, **kwargs)
        return printed.getvalue()

    def test_zero_returns_without_calling_a_handler(self):
        handler = mock.Mock()
        self.run_menu({1: ("One", handler), 0: ("Back", None)}, ["0"])
        handler.assert_not_called()

    def test_handler_receives_the_extra_arguments(self):
        handler = mock.Mock()
        self.run_menu({1: ("One", handler), 0: ("Back", None)}, ["1", "0"], "session", "services")
        handler.assert_called_once_with("session", "services")

    def test_handler_with_no_arguments(self):
        handler = mock.Mock()
        self.run_menu({1: ("One", handler), 0: ("Back", None)}, ["1", "0"])
        handler.assert_called_once_with()

    def test_menu_is_shown_again_after_an_action(self):
        printed = self.run_menu({1: ("One", mock.Mock()), 0: ("Back", None)}, ["1", "0"])
        self.assertEqual(printed.count("TEST MENU"), 2)

    def test_back_inside_a_handler_shows_the_menu_again(self):
        handler = mock.Mock(side_effect=Back)
        printed = self.run_menu({1: ("One", handler), 0: ("Back", None)}, ["1", "0"])
        self.assertEqual(printed.count("TEST MENU"), 2)

    def test_app_error_is_printed_and_the_menu_continues(self):
        handler = mock.Mock(side_effect=ValidationError("Bad input."))
        printed = self.run_menu({1: ("One", handler), 0: ("Back", None)}, ["1", "0"])
        self.assertIn("[x] Bad input.", printed)
        self.assertEqual(printed.count("TEST MENU"), 2)

    def test_out_of_range_choice_is_asked_again(self):
        handler = mock.Mock()
        self.run_menu({1: ("One", handler), 0: ("Back", None)}, ["7", "1", "0"])
        handler.assert_called_once_with()

    def test_menu_numbers_do_not_have_to_start_at_one(self):
        handler = mock.Mock()
        self.run_menu({2: ("Two", handler), 3: ("Three", None), 0: ("Back", None)}, ["2", "0"])
        handler.assert_called_once_with()

    def test_before_runs_each_time_the_menu_is_drawn(self):
        before = mock.Mock()
        self.run_menu({1: ("One", mock.Mock()), 0: ("Back", None)}, ["1", "0"], before=before)
        self.assertEqual(before.call_count, 2)

    def test_app_error_in_before_is_shown_and_closes_the_menu(self):
        before = mock.Mock(side_effect=ValidationError("Cannot load."))
        printed = self.run_menu({1: ("One", mock.Mock()), 0: ("Back", None)}, [], before=before)
        self.assertIn("[x] Cannot load.", printed)
        self.assertNotIn("TEST MENU", printed)

if __name__ == "__main__":
    unittest.main()
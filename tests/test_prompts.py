"""Skeleton: shared input helpers (cli/prompts.py). The stubs at the bottom are P2's."""

import io
import unittest
from contextlib import redirect_stdout
from datetime import date
from unittest import mock

from app.cli import prompts
from app.cli.prompts import Back, LogOut
from app.utils.errors import PermissionDenied, ValidationError
from tests.base import todo


def answer(func, *lines, **kwargs):
    """Call func(**kwargs) with `lines` as the keyboard input; return (result, printed text)."""
    out = io.StringIO()
    with mock.patch("builtins.input", side_effect=list(lines)), redirect_stdout(out):
        result = func(**kwargs)
    return result, out.getvalue()


def prompts_of(func, *lines, **kwargs):
    """Call func(**kwargs) with `lines` as the keyboard input; return the prompts it showed."""
    with mock.patch("builtins.input", side_effect=list(lines)) as keyboard, redirect_stdout(io.StringIO()):
        func(**kwargs)
    return [call.args[0] for call in keyboard.call_args_list]


class TestPromptFormat(unittest.TestCase):
    """Every prompt is "question [answers, Enter = ..., b = back, q = log out]: "."""

    def test_every_ask_function_shows_its_keys_in_square_brackets(self):
        cases = [
            (prompts.ask, ["x"], {"prompt": "Name"},
             "Name [b = back, q = log out]: "),
            (prompts.ask, [""], {"prompt": "Comment", "optional": True},
             "Comment [Enter = skip, b = back, q = log out]: "),
            (prompts.ask, [""], {"prompt": "First name (now: Alice)", "optional": True, "enter": "keep"},
             "First name (now: Alice) [Enter = keep, b = back, q = log out]: "),
            (prompts.ask_text, ["x"], {"prompt": "Note"},
             "Note [b = back, q = log out]: "),
            (prompts.ask_int, ["3"], {"prompt": "Mood", "lo": 1, "hi": 6},
             "Mood [1-6, b = back, q = log out]: "),
            (prompts.ask_choice, ["1"], {"prompt": "Which?", "options": ["one", "two"]},
             "Which? [1-2, b = back, q = log out]: "),
            (prompts.ask_yes_no, ["y"], {"prompt": "Sure?"},
             "Sure? [y/n, Enter = no, b = back, q = log out]: "),
            (prompts.ask_yes_no, ["y"], {"prompt": "Sure?", "default": True},
             "Sure? [y/n, Enter = yes, b = back, q = log out]: "),
        ]
        for func, lines, kwargs, expected in cases:
            with self.subTest(func=func.__name__, kwargs=kwargs):
                self.assertEqual(prompts_of(func, *lines, **kwargs), [expected])

    def test_keys_hint(self):
        self.assertEqual(prompts.keys_hint("1-5", back=False), "[1-5, q = log out]")
        self.assertEqual(prompts.keys_hint("c = confirm, x = cancel"),
                         "[c = confirm, x = cancel, b = back, q = log out]")


class TestAsk(unittest.TestCase):
    def test_returns_stripped_text(self):
        self.assertEqual(answer(prompts.ask, "  hello  ", prompt="Say")[0], "hello")

    def test_b_goes_back_and_q_logs_out(self):
        for text, key in (("b", Back), ("B", Back), (" b ", Back),
                          ("q", LogOut), ("Q", LogOut), (" q ", LogOut)):
            with self.subTest(text=text), self.assertRaises(key):
                answer(prompts.ask, text, prompt="Say")

    def test_optional_and_empty_is_none(self):
        self.assertIsNone(answer(prompts.ask, "", prompt="Say", optional=True)[0])

    def test_required_and_empty_asks_again(self):
        result, out = answer(prompts.ask, "", "hi", prompt="Say")
        self.assertEqual(result, "hi")
        self.assertIn("[!]", out)

    def test_a_validation_error_asks_again(self):
        def no_x(text):
            if "x" in text:
                raise ValidationError("No x, please.")
            return text.upper()
        result, out = answer(prompts.ask, "xyz", "abc", prompt="Say", validator=no_x)
        self.assertEqual(result, "ABC")
        self.assertIn("No x, please.", out)


class TestAskHelpers(unittest.TestCase):
    def test_ask_int(self):
        result, out = answer(prompts.ask_int, "seven", "9", "3", prompt="Mood", lo=1, hi=6)
        self.assertEqual(result, 3)
        self.assertEqual(out.count("Please type a number from 1 to 6."), 2)

    def test_ask_choice_returns_an_index(self):
        result, out = answer(prompts.ask_choice, "2", prompt="Pick", options=["a", "b", "c"])
        self.assertEqual(result, 1)
        self.assertIn(" 3 c", out)

    def test_ask_yes_no(self):
        self.assertFalse(answer(prompts.ask_yes_no, "", prompt="Sure?")[0])
        self.assertTrue(answer(prompts.ask_yes_no, "", prompt="Sure?", default=True)[0])
        self.assertTrue(answer(prompts.ask_yes_no, "maybe", "YES", prompt="Sure?")[0])
        self.assertFalse(answer(prompts.ask_yes_no, "n", prompt="Sure?", default=True)[0])
        with self.assertRaises(Back):
            answer(prompts.ask_yes_no, "b", prompt="Sure?")
        with self.assertRaises(LogOut):
            answer(prompts.ask_yes_no, "q", prompt="Sure?")

    def test_upper_and_lower_case_both_work(self):
        for text, expected in (("y", True), ("Y", True), ("Yes", True), ("n", False), ("N", False), ("NO", False)):
            with self.subTest(text=text):
                self.assertEqual(answer(prompts.ask_yes_no, text, prompt="Sure?")[0], expected)
        for text, key in (("B", Back), ("Q", LogOut)):
            with self.subTest(text=text), self.assertRaises(key):
                answer(prompts.ask_yes_no, text, prompt="Sure?")

    def test_ask_text_limits_the_length(self):
        result, out = answer(prompts.ask_text, "toolong", "ok", prompt="Text", max_len=5)
        self.assertEqual(result, "ok")
        self.assertIn("5 characters", out)


class TestRunMenu(unittest.TestCase):
    def test_dispatches_and_survives_every_kind_of_error(self):
        calls = []

        def works(session, s):
            calls.append((session, s))

        def not_written(session, s):
            raise NotImplementedError("P9: demo")

        def refused(session, s):
            raise PermissionDenied("Not for you.")

        def broken(session, s):
            return 1 / 0

        def goes_back(session, s):
            raise Back()

        entries = [("Works", works), ("Todo", not_written), ("Refused", refused),
                   ("Broken", broken), ("Back", goes_back)]
        with self.assertLogs("app.cli.prompts", level="ERROR"):
            _, out = answer(prompts.run_menu, "1", "2", "3", "4", "5", "b",
                            title="Test menu", entries=entries, session="S", services="X")
        self.assertEqual(calls, [("S", "X")])
        self.assertIn("TEST MENU", out)
        self.assertIn("Coming soon", out)
        self.assertIn("P9: demo", out)
        self.assertIn("[x]  Not for you.", out)
        self.assertIn("Something went wrong", out)

    def menu(self, *lines, main=False, action=lambda session, s: None):
        return answer(prompts.run_menu, *lines, title="Menu", entries=[("One", action)],
                      session=None, services=None, main=main)[1]

    def prompts_shown(self, lines, main):
        """Run a two-option menu; return (the prompt texts it showed, the printed output)."""
        out = io.StringIO()
        entries = [("One", lambda session, s: None), ("Two", lambda session, s: None)]
        with mock.patch("builtins.input", side_effect=lines) as keyboard, redirect_stdout(out):
            try:
                prompts.run_menu("Menu", entries, None, None, main=main)
            except LogOut:
                pass
        return [call.args[0] for call in keyboard.call_args_list], out.getvalue()

    def test_a_sub_menu_shows_its_keys_in_the_prompt_and_b_closes_it(self):
        shown, _ = self.prompts_shown(["b"], main=False)
        self.assertEqual(shown, ["Choose [1-2, b = back, q = log out]: "])

    def test_a_main_menu_has_no_back(self):
        shown, out = self.prompts_shown(["b", "q"], main=True)
        self.assertEqual(shown, ["Choose [1-2, q = log out]: "] * 2)
        self.assertIn("This is the main menu. Type q to log out.", out)

    def test_q_logs_out_from_a_menu_and_from_inside_an_option(self):
        def asks_something(session, s):
            prompts.ask("Name")
        for lines in (["q"], ["1", "q"]):
            with self.subTest(lines=lines), self.assertRaises(LogOut):
                self.menu(*lines, action=asks_something)

    def test_there_is_no_0(self):
        self.assertIn("Please type a number from 1 to 1.", self.menu("0", "b"))

    def test_end_of_input_is_passed_on(self):
        def ends(session, s):
            raise EOFError()
        with self.assertRaises(EOFError):
            answer(prompts.run_menu, "1", title="Menu", entries=[("Ends", ends)],
                   session=None, services=None)


class TestP2Prompts(unittest.TestCase):
    @todo("P2")
    def test_ask_date_rejects_impossible_dates(self):
        result, out = answer(prompts.ask_date, "2026-02-30", "2026-11-12", prompt="Date")
        self.assertEqual(result, date(2026, 11, 12))
        self.assertIn("not a real date", out)

    @todo("P2")
    def test_ask_multi_choice_returns_indices(self):
        options = ["Anxiety", "Depression", "Insomnia"]
        self.assertEqual(answer(prompts.ask_multi_choice, "1, 3", prompt="Pick", options=options)[0], [0, 2])
        self.assertEqual(answer(prompts.ask_multi_choice, "", prompt="Pick", options=options,
                                current=[1])[0], [1])
        result, out = answer(prompts.ask_multi_choice, "4", "2", prompt="Pick", options=options)
        self.assertEqual(result, [1])
        self.assertIn("[!]", out)

    @todo("P2")
    def test_ask_multiline_reads_until_an_empty_line(self):
        self.assertEqual(answer(prompts.ask_multiline, "line one", "line two", "", prompt="Write")[0],
                         "line one\nline two")
        self.assertEqual(answer(prompts.ask_multiline, "", prompt="Write")[0], "")

    @todo("P2")
    def test_show_table_shows_every_row_and_none_as_a_dash(self):
        _, out = answer(prompts.show_table, headers=["Name", "Mood"],
                        rows=[["Alice Smith", 2], ["Carl", None]])
        self.assertIn("Name", out)
        self.assertIn("Alice Smith", out)
        carl = [line for line in out.splitlines() if "Carl" in line][0]
        self.assertIn("-", carl)

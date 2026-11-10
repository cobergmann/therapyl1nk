"""P4: the text week view (cli/calendar_view.py)."""

import io
import unittest
from contextlib import redirect_stdout
from datetime import date, datetime, time, timedelta
from unittest import mock

from app.cli.calendar_view import pick_slot, render_week
from app.cli.prompts import Back, LogOut
from app.services.booking import Slot
from app.utils.constants import SlotStatus
from tests.base import todo

MONDAY = date(2026, 11, 9)


def make_week():
    """40 slots: Mon 09:00 past, Tue 10:00 confirmed (mine), Wed 11:00 requested, the rest free."""
    slots = [Slot(start=datetime.combine(MONDAY + timedelta(days=day), time(hour)), status=SlotStatus.FREE)
             for day in range(5) for hour in range(9, 17)]
    slots[0].status = SlotStatus.PAST
    slots[9].status, slots[9].mine = SlotStatus.CONFIRMED, True
    slots[18].status = SlotStatus.REQUESTED
    return slots


class TestRenderWeek(unittest.TestCase):
    @todo("P4")
    def test_shows_days_hours_and_a_legend(self):
        text = render_week(make_week(), MONDAY)
        for part in ("Mon 09", "Fri 13", "09:00", "16:00", "R", "C", "*", "--"):
            self.assertIn(part, text)
        self.assertNotIn("17:00", text)

    @todo("P4")
    def test_plain_ascii_only(self):
        self.assertTrue(all(ord(ch) < 128 for ch in render_week(make_week(), MONDAY)))


class TestPickSlot(unittest.TestCase):
    def pick(self, *lines):
        out = io.StringIO()
        with mock.patch("builtins.input", side_effect=list(lines)), redirect_stdout(out):
            return pick_slot(make_week(), MONDAY), out.getvalue()

    @todo("P4")
    def test_a_free_slot_returns_its_start(self):
        self.assertEqual(self.pick("thu 14:00")[0], datetime(2026, 11, 12, 14))

    @todo("P4")
    def test_taken_or_nonsense_asks_again(self):
        result, out = self.pick("Tue 10:00", "Sun 10:00", "hello", "Thu 14:00")
        self.assertEqual(result, datetime(2026, 11, 12, 14))
        self.assertEqual(out.count("[!]"), 3)

    @todo("P4")
    def test_n_p_b_and_q(self):
        self.assertEqual(self.pick("n")[0], "next")
        self.assertEqual(self.pick("p")[0], "prev")
        with self.assertRaises(Back):
            self.pick("b")
        with self.assertRaises(LogOut):
            self.pick("q")

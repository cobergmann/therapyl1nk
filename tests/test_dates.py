"""Skeleton: every conversion between strings and dates (utils/dates.py)."""

import unittest
from datetime import date, datetime

from app.utils import dates


class TestDates(unittest.TestCase):
    def test_to_str(self):
        self.assertEqual(dates.to_str(datetime(2026, 11, 12, 14, 0, 0, 123456)), "2026-11-12T14:00:00")
        self.assertEqual(dates.to_str(date(2026, 11, 9)), "2026-11-09")
        with self.assertRaises(TypeError):
            dates.to_str("2026-11-09")

    def test_parse_round_trip(self):
        moment = datetime(2026, 11, 12, 14, 0)
        self.assertEqual(dates.parse_datetime(dates.to_str(moment)), moment)
        self.assertEqual(dates.parse_date(" 2026-11-09 "), date(2026, 11, 9))

    def test_impossible_dates_raise_value_error(self):
        for text in ("2026-02-30", "2026-13-01", "09/11/2026", ""):
            with self.subTest(text=text), self.assertRaises(ValueError):
                dates.parse_date(text)

    def test_week_start_is_the_monday(self):
        for day in (date(2026, 11, 9), date(2026, 11, 11), date(2026, 11, 15)):
            self.assertEqual(dates.week_start(day), date(2026, 11, 9))
        self.assertEqual(dates.week_start(datetime(2026, 11, 16, 9)), date(2026, 11, 16))

    def test_week_bounds(self):
        self.assertEqual(dates.week_bounds(date(2026, 11, 11)),
                         (datetime(2026, 11, 9), datetime(2026, 11, 16)))

    def test_human(self):
        self.assertEqual(dates.human(datetime(2026, 11, 12, 14, 0)), "Thu 12 Nov 2026 14:00")
        self.assertEqual(dates.human(date(2026, 11, 9)), "Mon 09 Nov 2026")
        self.assertEqual(dates.human_short(datetime(2026, 11, 12, 14, 0)), "Thu 12 Nov 14:00")

    def test_now_is_to_the_second(self):
        self.assertEqual(dates.now().microsecond, 0)
        self.assertEqual(len(dates.now_str()), 19)
        self.assertEqual(len(dates.today_str()), 10)

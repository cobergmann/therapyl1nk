"""P5: statistics (services/analytics.py). Needs pandas, like the assessor's machine.
The clock is frozen at Wed 11 Nov 2026 08:00 (tests/base.py)."""

import unittest
from datetime import date, datetime, timedelta

from app.models.mood import MoodEntry
from app.services.analytics import (AnalyticsService, low_streak, mood_frame, rolling_mean, trend,
                                    weekly_mean)
from app.utils import dates
from tests.base import ServiceTestCase, todo

try:
    import pandas as pd
except ImportError:   # python main.py --check says how to install it
    pd = None

NEEDS_PANDAS = unittest.skipIf(pd is None, "pandas is not installed")


def moods(*levels, start=date(2026, 11, 1)):
    """One entry per day from `start`, with these levels."""
    return [MoodEntry(patient_id=1, date=dates.to_str(start + timedelta(days=i)), level=level)
            for i, level in enumerate(levels)]


@NEEDS_PANDAS
class TestPureFunctions(unittest.TestCase):
    @todo("P5")
    def test_mood_frame(self):
        frame = mood_frame(moods(3, 4, 5))
        self.assertIsInstance(frame.index, pd.DatetimeIndex)
        self.assertEqual(list(frame["level"]), [3, 4, 5])
        self.assertEqual(str(frame["level"].dtype), "int64")
        self.assertTrue(mood_frame([]).empty)

    @todo("P5")
    def test_weekly_mean(self):
        # 2026-11-02 is a Monday: a week of 4s, then a week of 2s
        frame = mood_frame(moods(*([4] * 7 + [2] * 7), start=date(2026, 11, 2)))
        self.assertEqual(list(weekly_mean(frame)), [4.0, 2.0])

    @todo("P5")
    def test_rolling_mean(self):
        self.assertEqual(rolling_mean(mood_frame(moods(1, 1, 1, 6, 6, 6, 6, 6, 6, 6))), 6.0)
        self.assertIsNone(rolling_mean(mood_frame([])))

    @todo("P5")
    def test_low_streak(self):
        self.assertEqual(low_streak(mood_frame(moods(5, 2, 1, 2))), 3)
        self.assertEqual(low_streak(mood_frame(moods(1, 1, 5))), 0)
        self.assertEqual(low_streak(mood_frame([])), 0)

    @todo("P5")
    def test_trend(self):
        self.assertEqual(trend(mood_frame(moods(*([2] * 7 + [5] * 7)))), "up")
        self.assertEqual(trend(mood_frame(moods(*([5] * 7 + [2] * 7)))), "down")
        self.assertEqual(trend(mood_frame(moods(*([4] * 14)))), "flat")


@NEEDS_PANDAS
class TestAnalyticsService(ServiceTestCase):
    def setUp(self):
        super().setUp()
        self.analytics = AnalyticsService(self.repo, self.login("mhwp1"))

    @todo("P5")
    def test_patient_summary_shape(self):
        row = self.analytics.patient_summary(self.login("patient8").user, [], [])
        self.assertEqual(set(row), {"patient", "last_mood", "avg7", "low_streak", "next_appointment"})
        self.assertEqual((row["last_mood"], row["avg7"], row["next_appointment"]), (None, None, None))

    @todo("P5")
    def test_dashboard_has_a_row_per_patient(self):
        rows = self.analytics.dashboard(self.user_id("mhwp1"))
        self.assertEqual([r["patient"].username for r in rows], ["patient1", "patient2", "patient3"])
        self.assertGreaterEqual(rows[0]["low_streak"], 3)                         # seeded bad days
        self.assertEqual(rows[0]["next_appointment"], datetime(2026, 11, 12, 10))

    @todo("P5")
    def test_admin_summary(self):
        summary = AnalyticsService(self.repo, self.login("admin")).admin_summary()
        self.assertEqual((summary["patients"], summary["mhwps"], summary["unallocated"], summary["disabled"]),
                         (8, 3, 1, 0))
        per_mhwp = {row["mhwp"].username: row for row in summary["per_mhwp"]}
        self.assertEqual(per_mhwp["mhwp1"]["patients"], 3)
        self.assertEqual(per_mhwp["mhwp1"]["confirmed_this_week"], 2)   # Mon 9 and Thu 12 Nov

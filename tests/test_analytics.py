"""P5: mood seed data, statistics, and the week-1 MHWP menu."""

from __future__ import annotations

import io
import unittest
from contextlib import redirect_stdout
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest import mock


from app.cli.admin_menu import run as run_admin_menu
from app.cli.charts import text_bar_chart, write_html_chart
from app.cli.mhwp_menu import run
from app.cli.patient_menu import run as run_patient_menu
from app.cli import app as cli_app
from app.models.mood import MoodEntry
from app.services.analytics import (
    AnalyticsService,
    format_trend_summary,
    longest_low_streak,
    low_streak,
    mood_frame,
    rolling_mean,
    trend,
    weekly_mean,
)
from app.storage.seed import MOOD_DAYS, MOOD_USERNAMES
from tests.base import RepoTestCase


class TestMoodStatistics(unittest.TestCase):
    def test_weekly_mean_of_one_working_week(self):
        moods = [MoodEntry(1, f"2026-11-{day:02d}", 5) for day in range(9, 14)]
        means = weekly_mean(mood_frame(moods))
        self.assertEqual(len(means), 1)
        self.assertEqual(float(means.iloc[0]), 5.0)

    def test_trend_low_streak_and_rolling_mean(self):
        levels = [6, 5, 4, 3, 2, 2, 2]
        moods = [MoodEntry(1, f"2026-11-{9 + index:02d}", level) for index, level in enumerate(levels)]
        frame = mood_frame(moods)
        self.assertEqual(trend(frame), "down")
        self.assertEqual(low_streak(frame), 3)
        self.assertAlmostEqual(rolling_mean(frame, 7), sum(levels) / 7)

    def test_a_gap_ends_the_low_streak(self):
        moods = [
            MoodEntry(1, "2026-11-09", 2),
            MoodEntry(1, "2026-11-11", 2),
            MoodEntry(1, "2026-11-12", 2),
        ]
        self.assertEqual(low_streak(mood_frame(moods)), 2)

    def test_longest_low_streak_keeps_the_earlier_run(self):
        levels = [2, 2, 2, 2, 5, 2, 2]
        moods = [MoodEntry(1, f"2026-11-{9 + index:02d}", level) for index, level in enumerate(levels)]
        frame = mood_frame(moods)
        self.assertEqual(low_streak(frame), 2)
        self.assertEqual(longest_low_streak(frame), 4)

    def test_a_flat_series_and_an_empty_series(self):
        moods = [MoodEntry(1, f"2026-11-{9 + index:02d}", 4) for index in range(4)]
        frame = mood_frame(moods)
        self.assertEqual(trend(frame), "flat")
        self.assertEqual(low_streak(frame), 0)
        self.assertEqual(rolling_mean(mood_frame([]), 7), 0.0)
        self.assertEqual(trend(mood_frame([]), 7), "flat")
        self.assertEqual(low_streak(mood_frame([])), 0)
        self.assertEqual(len(weekly_mean(mood_frame([]))), 0)

    def test_an_upward_series(self):
        levels = [2, 2, 3, 4, 5, 6]
        moods = [MoodEntry(1, f"2026-11-{9 + index:02d}", level) for index, level in enumerate(levels)]
        self.assertEqual(trend(mood_frame(moods)), "up")


class TestAnalyticsPlaceholders(RepoTestCase):
    def test_dashboard_uses_stored_moods(self):
        session = self.login("mhwp1")
        service = AnalyticsService(self.repo, session)
        rows = service.dashboard(session.user.id)
        self.assertEqual([row["name"] for row in rows], ["Alice Smith", "Omar Haddad", "Carl Wu"])
        alice = rows[0]
        self.assertEqual(alice["last_mood"].level, 2)
        self.assertEqual(alice["low_streak"], 3)
        self.assertEqual(alice["longest_streak"], 3)
        self.assertIn("longest low-mood streak 3 days", format_trend_summary(alice))
        self.assertIn("not a diagnosis", format_trend_summary(alice))
        self.assertAlmostEqual(alice["avg7"], 18 / 7)
        self.assertEqual(alice["trend"], "down")
        self.assertIsNone(alice["next_appointment"])
        alerts = service.alerts(session.user.id)
        self.assertEqual(len(alerts), 1)
        self.assertIn("Alice Smith", alerts[0])
        self.assertIn("not a diagnosis", alerts[0])
        notes = service.email_alerts(session.user.id)
        self.assertEqual(len(notes), 1)
        self.assertIn("outbox", notes[0])
        self.assertEqual(len(self.repo.get_all("email_log")), 1)
        self.assertEqual(service.email_alerts(session.user.id), [])

    def test_admin_summary_counts_the_demo_users(self):
        service = AnalyticsService(self.repo, self.login("admin"))
        admin = service.admin_summary()
        self.assertEqual(admin["patients"], 8)
        self.assertEqual(admin["mhwps"], 3)
        self.assertEqual(admin["unallocated"], 1)
        self.assertEqual(admin["disabled"], 0)
        self.assertEqual(admin["week_start"], date.today() - timedelta(days=date.today().weekday()))
        self.assertEqual(
            [(row["name"], row["patients"], row["confirmed_this_week"]) for row in admin["per_mhwp"]],
            [("Ben Jones", 3, 0), ("Priya Shah", 2, 0), ("Tom O'Neill", 2, 0)],
        )

    def test_only_confirmed_bookings_this_week_are_counted(self):
        service = AnalyticsService(self.repo, self.login("admin"))
        mhwp = self.repo.get_user_by_username("mhwp1")
        alice = self.repo.get_user_by_username("patient1")
        monday = date.today() - timedelta(days=date.today().weekday())
        self._add_appointment(alice["id"], mhwp["id"], monday, "CONFIRMED")
        self._add_appointment(alice["id"], mhwp["id"], monday, "REQUESTED")
        self._add_appointment(alice["id"], mhwp["id"], monday + timedelta(days=7), "CONFIRMED")
        ben = service.admin_summary()["per_mhwp"][0]
        self.assertEqual(ben["name"], "Ben Jones")
        self.assertEqual(ben["confirmed_this_week"], 1)

    def _add_appointment(self, patient_id, mhwp_id, day, status):
        start = datetime(day.year, day.month, day.day, 10, 0)
        self.repo.add("appointments", {
            "patient_id": patient_id,
            "mhwp_id": mhwp_id,
            "start": start.strftime("%Y-%m-%dT%H:%M"),
            "end": start.replace(hour=11).strftime("%Y-%m-%dT%H:%M"),
            "status": status,
            "cancelled_by": None,
            "reason": "",
        })

    def test_seed_covers_allocated_patients_and_leaves_hugo_blank(self):
        moods = self.repo.get_all("moods")
        self.assertEqual(len(moods), len(MOOD_USERNAMES) * MOOD_DAYS)
        pairs = [(mood["patient_id"], mood["date"]) for mood in moods]
        self.assertEqual(len(pairs), len(set(pairs)))
        self.assertTrue(all(1 <= mood["level"] <= 6 for mood in moods))

        hugo = self.repo.get_user_by_username("patient8")
        self.assertEqual(self.repo.find("moods", patient_id=hugo["id"]), [])

        alice = self.repo.get_user_by_username("patient1")
        alice_moods = sorted(self.repo.find("moods", patient_id=alice["id"]), key=lambda mood: mood["date"])
        self.assertEqual([mood["level"] for mood in alice_moods[-3:]], [2, 2, 2])
        self.assertEqual(alice_moods[-1]["date"], date.today().isoformat())
        self.assertEqual(alice_moods[-1]["comment"], "Hard to get going today.")
        parsed = [date.fromisoformat(mood["date"]) for mood in alice_moods]
        for earlier, later in zip(parsed, parsed[1:]):
            self.assertEqual((later - earlier).days, 1)

        frame = mood_frame([MoodEntry.from_dict(mood) for mood in alice_moods])
        self.assertEqual(low_streak(frame), 3)
        self.assertEqual(trend(frame), "down")

    def test_charts_draw_a_bar_and_an_html_file(self):
        moods = [MoodEntry(1, "2026-11-09", 6), MoodEntry(1, "2026-11-10", 2)]
        chart = text_bar_chart(moods, 14)
        self.assertIn("############", chart)
        self.assertIn("Very good", chart)
        self.assertIn("####", chart)
        self.assertIn("Bad", chart)
        self.assertEqual(text_bar_chart([], 14), "No mood entries.")
        from app.models.user import Patient
        patient = Patient("patient1", "Alice", "Smith", "alice@example.com", user_id=5)
        path = write_html_chart(patient, moods, Path(self.tmp.name))
        page = path.read_text(encoding="utf-8")
        self.assertEqual(path.name, "patient1_mood.html")
        self.assertIn("<svg", page)
        self.assertIn("not a diagnosis", page)
        self.assertIn("Alice Smith", page)


class TestMhwpMenu(RepoTestCase):
    def _run(self, answers):
        session = self.login("mhwp1")
        services = cli_app.build_services(self.repo, session)
        services.analytics = AnalyticsService(self.repo, session)
        output = io.StringIO()
        with (mock.patch("builtins.input", side_effect=answers),
              mock.patch("app.cli.mhwp_menu.webbrowser.open"),
              redirect_stdout(output)):
            run(session, services)
        return output.getvalue()

    def test_dashboard_option_shows_patients_and_a_chart(self):
        text = self._run(["4", "1", "0"])
        self.assertIn("DASHBOARD  (3 patients)", text)
        self.assertIn("Alice Smith", text)
        self.assertIn("Bad (2)", text)
        self.assertIn("3 days", text)
        self.assertIn("trend: down", text)
        self.assertIn("longest low-mood streak 3 days", text)
        self.assertIn("saved to the outbox", text)
        self.assertIn("patient1_mood.html", text)
        self.assertIn("not a diagnosis", text)
        self.assertTrue((Path(self.repo.data_folder) / "exports" / "patient1_mood.html").is_file())

    def test_calendar_and_requests_remain_placeholders_records_are_available(self):
        text = self._run(["1", "2", "3", "q", "0"])
        self.assertEqual(text.count("coming soon"), 2)
        self.assertIn("Omar Haddad (patient2)", text)

    def test_patient_mood_trend_shows_the_same_summary(self):
        session = self.login("patient1")
        service = cli_app.build_services(self.repo, session)
        output = io.StringIO()
        with (
            mock.patch("builtins.input", side_effect=["2", "3", "", "0", "0"]),
            redirect_stdout(output),
        ):
            run_patient_menu(service)
        text = output.getvalue()
        self.assertIn("7-day average", text)
        self.assertIn("30-day average", text)
        self.assertIn("longest low-mood streak 3 days", text)
        self.assertIn("trend: down", text)
        self.assertIn("not a diagnosis", text)

    def test_q_logs_out_and_a_bad_choice_is_rejected(self):
        self.assertIn("MHWP MENU", self._run(["q"]))
        text = self._run(["nope", "0"])
        self.assertIn("whole number", text)


    def test_admin_summary_is_on_the_admin_menu(self):
        session = self.login("admin")
        service = cli_app.build_services(self.repo, session)
        output = io.StringIO()

        with (
            mock.patch("builtins.input", side_effect=["5", "0"]),
            redirect_stdout(output),
        ):
            run_admin_menu(service)

        text = output.getvalue()

        self.assertIn("SUMMARY", text)
        self.assertIn("Patients: 8", text)
        self.assertIn("Unallocated: 1", text)
        self.assertIn("Ben Jones", text)
        self.assertNotIn("coming soon", text)


    def test_show_menus_opens_the_menu_for_each_supported_role(self):
        mhwp = self.login("mhwp1")
        patient = self.login("patient1")

        mhwp_output = io.StringIO()
        patient_output = io.StringIO()

        with (
            mock.patch("builtins.input", side_effect=["0"]),
            redirect_stdout(mhwp_output),
        ):
            cli_app.show_menus(mhwp, self.repo)

        with (
            mock.patch("builtins.input", side_effect=["0"]),
            redirect_stdout(patient_output),
        ):
            cli_app.show_menus(patient, self.repo)

        self.assertIn("MHWP MENU", mhwp_output.getvalue())
        self.assertIn("PATIENT MENU", patient_output.getvalue())
        self.assertNotIn("MHWP MENU", patient_output.getvalue())

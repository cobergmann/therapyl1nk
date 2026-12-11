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
    format_risk_weights,
    format_trend_summary,
    longest_low_streak,
    low_streak,
    mood_frame,
    risk_score,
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
        moods = [
            MoodEntry(1, f"2026-11-{9 + index:02d}", level)
            for index, level in enumerate(levels)
        ]
        frame = mood_frame(moods)
        self.assertEqual(trend(frame), "down")
        self.assertEqual(low_streak(frame), 4)
        self.assertAlmostEqual(rolling_mean(frame, 7), sum(levels) / 7)

    def test_level_3_continues_a_low_streak(self):
        levels = [4] + [3] * 9 + [2] * 3
        moods = [
            MoodEntry(1, f"2026-11-{1 + index:02d}", level)
            for index, level in enumerate(levels)
        ]
        frame = mood_frame(moods)
        self.assertEqual(low_streak(frame), 12)
        self.assertEqual(longest_low_streak(frame), 12)

    def test_a_gap_ends_the_low_streak(self):
        moods = [
            MoodEntry(1, "2026-11-09", 2),
            MoodEntry(1, "2026-11-11", 2),
            MoodEntry(1, "2026-11-12", 2),
        ]
        self.assertEqual(low_streak(mood_frame(moods)), 2)

    def test_longest_low_streak_keeps_the_earlier_run(self):
        levels = [2, 2, 2, 2, 5, 2, 2]
        moods = [
            MoodEntry(1, f"2026-11-{9 + index:02d}", level)
            for index, level in enumerate(levels)
        ]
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
        moods = [
            MoodEntry(1, f"2026-11-{9 + index:02d}", level)
            for index, level in enumerate(levels)
        ]
        self.assertEqual(trend(mood_frame(moods)), "up")

    def test_risk_score_uses_the_published_weights(self):
        self.assertEqual(risk_score(0, "flat", None), 0)
        self.assertEqual(risk_score(0, "up", None), 0)
        self.assertEqual(risk_score(0, "down", None), 4)
        self.assertEqual(risk_score(3, "flat", None), 6)
        self.assertEqual(risk_score(7, "flat", None), 14)
        self.assertEqual(risk_score(8, "flat", None), 14)
        self.assertEqual(risk_score(0, "flat", 1), 8)
        self.assertEqual(risk_score(0, "flat", 3), 24)
        self.assertEqual(risk_score(3, "down", 2), 6 + 4 + 16)
        text = format_risk_weights()
        self.assertIn("PHQ-9 item 9 x 8", text)
        self.assertIn("low-mood streak x 2, at most 7 days", text)
        self.assertIn("4 when the 7-day mood trend is down", text)
        self.assertIn("level 3 (Low) or below", text)
        self.assertNotIn("missed", text)
        self.assertIn("cannot cancel the other points", text)
        self.assertIn("not a diagnosis", text)


class TestAnalyticsPlaceholders(RepoTestCase):
    def test_dashboard_uses_stored_moods(self):
        session = self.login("mhwp1")
        service = AnalyticsService(self.repo, session)
        rows = service.dashboard(session.user.id)
        self.assertEqual(
            [row["name"] for row in rows], ["Alice Smith", "Omar Haddad", "Carl Wu"]
        )
        self.assertLess(rows[1]["avg7"], rows[2]["avg7"])
        alice = rows[0]
        self.assertEqual(alice["last_mood"].level, 2)
        self.assertEqual(alice["low_streak"], 12)
        self.assertEqual(alice["longest_streak"], 12)
        self.assertIsNone(alice["phq9_item9"])
        self.assertEqual(alice["risk_score"], 18)
        self.assertIn("longest low-mood streak 12 days", format_trend_summary(alice))
        self.assertIn("not a diagnosis", format_trend_summary(alice))
        self.assertAlmostEqual(alice["avg7"], 18 / 7)
        self.assertEqual(alice["trend"], "down")
        self.assertTrue(self.repo.find("appointments", patient_id=alice["patient_id"]))
        if alice["next_appointment"] is not None:
            self.assertEqual(
                alice["next_appointment"]["patient_id"], alice["patient_id"]
            )
        alerts = service.alerts(session.user.id)
        self.assertEqual(len(alerts), 1)
        self.assertIn("Alice Smith", alerts[0])
        self.assertIn("not a diagnosis", alerts[0])
        notes = service.email_alerts(session.user.id)
        self.assertEqual(len(notes), 1)
        self.assertIn("outbox", notes[0])
        self.assertEqual(len(self.repo.get_all("email_log")), 1)
        self.assertEqual(service.email_alerts(session.user.id), [])

    def test_statistics_count_the_demo_users(self):
        service = AnalyticsService(self.repo, self.login("admin"))
        users = service.user_statistics()
        self.assertEqual(users["patients"], 8)
        self.assertEqual(users["mhwps"], 3)
        self.assertEqual(users["unallocated"], 1)
        self.assertEqual(users["disabled"], 0)
        self.assertEqual(
            [(row["name"], row["patients"]) for row in service.allocation_statistics()],
            [("Ben Jones", 3), ("Priya Shah", 2), ("Tom O'Neill", 2)],
        )
        self.assertEqual(
            {
                row["name"]: row["confirmed_this_week"]
                for row in service.booking_statistics()
            },
            {"Ben Jones": 5, "Priya Shah": 3, "Tom O'Neill": 2},
        )

    def test_only_confirmed_bookings_this_week_are_counted(self):
        service = AnalyticsService(self.repo, self.login("admin"))
        mhwp = self.repo.get_user_by_username("mhwp1")
        alice = self.repo.get_user_by_username("patient1")
        monday = date.today() - timedelta(days=date.today().weekday())

        # Counted against what the seed already gave Ben, so editing the seed
        # tables does not break this test.
        def ben():
            rows = service.booking_statistics()
            return next(row for row in rows if row["name"] == "Ben Jones")

        before = ben()["confirmed_this_week"]
        self._add_appointment(alice["id"], mhwp["id"], monday, "CONFIRMED")
        self._add_appointment(alice["id"], mhwp["id"], monday, "REQUESTED")
        self._add_appointment(
            alice["id"], mhwp["id"], monday + timedelta(days=7), "CONFIRMED"
        )
        self.assertEqual(ben()["confirmed_this_week"], before + 1)

    def _add_appointment(self, patient_id, mhwp_id, day, status, cancelled_by=None):
        start = datetime(day.year, day.month, day.day, 10, 0)
        self.repo.add(
            "appointments",
            {
                "patient_id": patient_id,
                "mhwp_id": mhwp_id,
                "start": start.strftime("%Y-%m-%dT%H:%M"),
                "end": start.replace(hour=11).strftime("%Y-%m-%dT%H:%M"),
                "status": status,
                "cancelled_by": cancelled_by,
                "reason": "",
            },
        )

    def test_dashboard_ranks_a_high_item_9_above_a_low_mood_streak(self):
        session = self.login("mhwp1")
        service = AnalyticsService(self.repo, session)
        alice = self.repo.get_user_by_username("patient1")
        omar = self.repo.get_user_by_username("patient2")
        carl = self.repo.get_user_by_username("patient3")
<<<<<<< Updated upstream
        yesterday = date.today() - timedelta(days=1)
        tomorrow = date.today() + timedelta(days=1)
        # Clear the seeded bookings so the weights below are exact.
        self.repo._save("appointments", [], audit=False)
        self._add_phq9(carl["id"], [0] * 8 + [1], "2026-01-01T10:00")
        self._add_phq9(carl["id"], [0] * 8 + [2], "2026-06-01T10:00")
        self.repo.add(
            "assessments",
            {
                "patient_id": carl["id"],
                "kind": "GAD7",
                "answers": [3] * 7,
                "total": 21,
                "band": "severe",
                "taken_at": "2026-07-01T10:00",
            },
        )
        self._add_appointment(
            omar["id"], mhwp["id"], yesterday, "CANCELLED", omar["id"]
        )
        self._add_appointment(
            omar["id"], mhwp["id"], yesterday, "CANCELLED", mhwp["id"]
        )
        self._add_appointment(omar["id"], mhwp["id"], tomorrow, "CANCELLED", omar["id"])
        self._add_appointment(omar["id"], mhwp["id"], yesterday, "CONFIRMED")
=======
        self._add_phq9(carl["id"], [0] * 8 + [1], "2026-01-01T10:00")
        self._add_phq9(carl["id"], [0] * 8 + [3], "2026-06-01T10:00")
        self.repo.add(
            "assessments",
            {
                "patient_id": carl["id"],
                "kind": "GAD7",
                "answers": [3] * 7,
                "total": 21,
                "band": "severe",
                "taken_at": "2026-07-01T10:00",
            },
        )
>>>>>>> Stashed changes
        rows = service.dashboard(session.user.id)
        by_id = {row["patient_id"]: row for row in rows}
        self.assertEqual(by_id[carl["id"]]["phq9_item9"], 3)
        self.assertEqual(by_id[carl["id"]]["risk_score"], 24)
        self.assertEqual(by_id[alice["id"]]["risk_score"], 18)
        self.assertEqual(by_id[omar["id"]]["risk_score"], 0)
        self.assertEqual(
            [row["name"] for row in rows],
            ["Carl Wu", "Alice Smith", "Omar Haddad"],
        )

    def _add_phq9(self, patient_id, answers, taken_at):
        self.repo.add(
            "assessments",
            {
                "patient_id": patient_id,
                "kind": "PHQ9",
                "answers": answers,
                "total": sum(answers),
                "band": "minimal",
                "taken_at": taken_at,
            },
        )

    def test_seeded_appointments_carry_the_right_timestamps(self):
        appointments = self.repo.get_all("appointments")
        self.assertTrue(appointments)

        for appointment in appointments:
            with self.subTest(appointment_id=appointment["id"]):
                self.assertIsNotNone(appointment["requested_at"])

                if appointment["status"] == "CONFIRMED":
                    self.assertIsNotNone(appointment["confirmed_at"])
                    self.assertIsNone(appointment["cancelled_at"])

                if appointment["status"] == "CANCELLED":
                    self.assertIsNotNone(appointment["cancelled_at"])
                    self.assertIsNotNone(
                        self.repo.get("users", appointment["cancelled_by"])
                    )
                    self.assertNotEqual(appointment["reason"], "")

                if appointment["status"] == "REQUESTED":
                    self.assertIsNone(appointment["confirmed_at"])

    def test_seed_covers_allocated_patients_and_leaves_hugo_blank(self):
        moods = self.repo.get_all("moods")
        self.assertEqual(len(moods), len(MOOD_USERNAMES) * MOOD_DAYS)
        pairs = [(mood["patient_id"], mood["date"]) for mood in moods]
        self.assertEqual(len(pairs), len(set(pairs)))
        self.assertTrue(all(1 <= mood["level"] <= 6 for mood in moods))

        hugo = self.repo.get_user_by_username("patient8")
        self.assertEqual(self.repo.find("moods", patient_id=hugo["id"]), [])

        alice = self.repo.get_user_by_username("patient1")
        alice_moods = sorted(
            self.repo.find("moods", patient_id=alice["id"]),
            key=lambda mood: mood["date"],
        )
        self.assertEqual([mood["level"] for mood in alice_moods[-3:]], [2, 2, 2])
        self.assertEqual(alice_moods[-1]["date"], date.today().isoformat())
        self.assertEqual(alice_moods[-1]["comment"], "Hard to get going today.")
        parsed = [date.fromisoformat(mood["date"]) for mood in alice_moods]
        for earlier, later in zip(parsed, parsed[1:]):
            self.assertEqual((later - earlier).days, 1)

        frame = mood_frame([MoodEntry.from_dict(mood) for mood in alice_moods])
        self.assertEqual(low_streak(frame), 12)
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
        with (
            mock.patch("builtins.input", side_effect=answers),
            mock.patch("app.cli.mhwp_menu.webbrowser.open"),
            redirect_stdout(output),
        ):
            run(session, services)
        return output.getvalue()

    def test_dashboard_option_shows_patients_and_a_chart(self):
        # "" answers the pause() after the chart is saved
        text = self._run(["4", "1", "", "0"])
        self.assertIn("DASHBOARD  (3 patients)", text)
        self.assertIn("Ranked order:", text)
<<<<<<< Updated upstream
        self.assertIn("1. Alice Smith - risk 10", text)
        self.assertLess(
            text.index("1. Alice Smith - risk 10"), text.index("2. Omar Haddad - risk ")
        )
        self.assertLess(
            text.index("2. Omar Haddad - risk "), text.index("3. Carl Wu - risk ")
        )
        self.assertIn("mood streak 3 x 2 = 6", text)
=======
        self.assertIn("1. Alice Smith - risk 18", text)
        self.assertLess(
            text.index("1. Alice Smith - risk 18"), text.index("2. Omar Haddad - risk ")
        )
        self.assertLess(
            text.index("2. Omar Haddad - risk "), text.index("3. Carl Wu - risk ")
        )
        self.assertIn("mood streak 12 days, 7 counted x 2 = 14", text)
>>>>>>> Stashed changes
        self.assertIn("mood trend down = 4", text)
        self.assertIn("14 + 4 + 0 = 18", text)
        self.assertIn("PHQ-9 item 9 x 8", text)
        self.assertNotIn("missed", text)
        self.assertIn("Alice Smith", text)
        self.assertIn("Bad (2)", text)
        self.assertIn("12 days", text)
        self.assertIn("trend: down", text)
        self.assertIn("longest low-mood streak 12 days", text)
        self.assertIn("saved to the outbox", text)
        self.assertIn("patient1_mood.html", text)
        self.assertIn("not a diagnosis", text)
        self.assertTrue(
            (Path(self.repo.data_folder) / "exports" / "patient1_mood.html").is_file()
        )

    def test_calendar_and_requests_are_available(self):
        text = self._run(
            [
                "1",
                "0",
                "2",
                "1",
                "0",
                "0",
                "3",
                "0",
                "0",
            ]
        )
        self.assertIn("Week from", text)
        self.assertIn("MANAGE APPOINTMENTS", text)
        self.assertIn("PENDING APPOINTMENT REQUESTS", text)
        self.assertIn("REQUESTED", text)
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
        self.assertIn("longest low-mood streak 12 days", text)
        self.assertIn("trend: down", text)
        self.assertIn("not a diagnosis", text)

    def test_zero_logs_out_and_a_bad_choice_is_rejected(self):
        self.assertIn("MHWP MENU", self._run(["0"]))
        text = self._run(["nope", "0"])
        self.assertIn("whole number", text)

    def test_service_statistics_are_on_the_admin_menu(self):
        session = self.login("admin")
        service = cli_app.build_services(self.repo, session)
        output = io.StringIO()

        # admin menu 5, then each view in turn, each followed by the pause,
        # then back and log out
        with (
            mock.patch(
                "builtins.input",
                side_effect=["5", "1", "", "2", "", "3", "", "0", "0"],
            ),
            redirect_stdout(output),
        ):
            run_admin_menu(service)

        text = output.getvalue()

        self.assertIn("SERVICE STATISTICS", text)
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

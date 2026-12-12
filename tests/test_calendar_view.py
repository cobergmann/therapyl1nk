
import io
import tempfile
import unittest

from contextlib import redirect_stdout
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from app.storage.repository import Repository
from app.storage.seed import create_demo_data
from app.services.auth import AuthService
from app.services.booking import BookingService
from app.cli.calendar_view import show_week, render_week, pick_slot


class TestCalendarView(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.repo = Repository(Path(self.temp_dir.name) / "data")
        create_demo_data(self.repo)

        self.patient = AuthService(self.repo).login("patient1", "")
        self.booking = BookingService(self.repo, self.patient)
        self.mhwp_id = self.patient.user.mhwp_id

        # Use next week's Monday to avoid testing past dates.
        today = date.today()
        self.week = today + timedelta(
            days=7 - today.weekday()
        )

    def get_slots(self):
        return self.booking.week_slots(self.mhwp_id, self.week)

    def test_week_has_40_slots(self):
        slots = self.get_slots()
        self.assertEqual(len(slots), 40)

    def test_calendar_displays_correct_week(self):
        calendar = render_week(self.get_slots(), self.week)
        friday = self.week + timedelta(days=4)

        self.assertIn(self.week.strftime("%d.%m.%Y"), calendar)
        self.assertIn(friday.strftime("%d.%m.%Y"), calendar)
        self.assertIn("[ - ]", calendar)

    def test_navigation_next_previous_back(self):
        with patch("builtins.input", side_effect=["N", "P", "0"]):
            output = io.StringIO()

            with redirect_stdout(output):
                result = show_week(
                    self.booking, self.mhwp_id, self.week
                )

        next_week = self.week + timedelta(days=7)

        self.assertIsNone(result)
        self.assertIn(
            next_week.strftime("%d.%m.%Y"),
            output.getvalue()
        )

    def test_select_free_slot(self):
        start = datetime.combine(
            self.week, datetime.min.time()
        ).replace(hour=10)

        with patch("builtins.input", side_effect=[
            self.week.strftime("%d.%m.%Y"), "10"
        ]):
            selected = pick_slot(self.get_slots())

        self.assertEqual(selected.start, start)
        self.assertEqual(selected.status, "free")

    def test_invalid_input_retries(self):
        valid_date = self.week.strftime("%d.%m.%Y")

        with patch("builtins.input", side_effect=[
            "invalid",
            valid_date, "18",
            valid_date, "10"
        ]):
            with redirect_stdout(io.StringIO()):
                selected = pick_slot(self.get_slots())

        self.assertEqual(selected.start.hour, 10)

    def test_outside_week_rejected(self):
        outside_date = (
            self.week + timedelta(days=7)
        ).strftime("%d.%m.%Y")

        valid_date = self.week.strftime("%d.%m.%Y")

        with patch("builtins.input", side_effect=[
            outside_date,
            valid_date, "10"
        ]):
            with redirect_stdout(io.StringIO()):
                selected = pick_slot(self.get_slots())

        self.assertEqual(selected.start.date(), self.week)

    def test_requested_and_confirmed_display(self):
        start = datetime.combine(
            self.week, datetime.min.time()
        ).replace(hour=11)

        appointment = self.booking.request(self.mhwp_id, start)

        calendar = render_week(self.get_slots(), self.week)
        self.assertIn("[R* ]", calendar)

        mhwp = AuthService(self.repo).login("mhwp1", "")
        BookingService(self.repo, mhwp).confirm(appointment.id)

        calendar = render_week(self.get_slots(), self.week)
        self.assertIn("[C* ]", calendar)

    def test_occupied_slot_rejected(self):
        start = datetime.combine(
            self.week, datetime.min.time()
        ).replace(hour=11)

        self.booking.request(self.mhwp_id, start)

        valid_date = self.week.strftime("%d.%m.%Y")

        with patch("builtins.input", side_effect=[
            valid_date, "11",
            valid_date, "10"
        ]):
            with redirect_stdout(io.StringIO()):
                selected = pick_slot(self.get_slots())

        self.assertEqual(selected.start.hour, 10)

    def test_back_during_hour_selection(self):
        valid_date = self.week.strftime("%d.%m.%Y")

        for command in ("Q", "q", "0"):
            with self.subTest(command=command):
                with patch(
                    "builtins.input",
                    side_effect=[valid_date, command],
                ):
                    with redirect_stdout(io.StringIO()):
                        result = show_week(
                            self.booking,
                            self.mhwp_id,
                            self.week,
                        )

                self.assertIsNone(result)


    def test_other_patients_appointments_have_no_asterisk(self):
        slots = self.get_slots()

        # Isolate the rendering test from existing demo appointments.
        for slot in slots:
            slot.status = "free"
            slot.mine = False
            slot.appointment_id = None

        slot = slots[0]
        slot.status = "requested"

        calendar = render_week(slots, self.week)

        self.assertIn("[ R ]", calendar)
        self.assertNotIn("R*", calendar)

        slot.status = "confirmed"

        calendar = render_week(slots, self.week)

        self.assertIn("[ C ]", calendar)
        self.assertNotIn("C*", calendar)

    def test_mhwp_calendar_has_no_asterisk(self):
        start = datetime.combine(
            self.week, datetime.min.time()
        ).replace(hour=11)

        appointment = self.booking.request(self.mhwp_id, start)

        mhwp = AuthService(self.repo).login("mhwp1", "")
        mhwp_booking = BookingService(self.repo, mhwp)

        slots = mhwp_booking.week_slots(
            mhwp.user.id, self.week
        )

        calendar = render_week(slots, self.week)

        self.assertIn("[ R ]", calendar)
        self.assertNotIn("*", calendar)

        mhwp_booking.confirm(appointment.id)

        slots = mhwp_booking.week_slots(
            mhwp.user.id, self.week
        )

        calendar = render_week(slots, self.week)

        self.assertIn("[ C ]", calendar)
        self.assertNotIn("*", calendar)

    def test_ownership_legend_only_shown_to_patients(self):
        patient_output = io.StringIO()

        with patch("builtins.input", side_effect=["0"]):
            with redirect_stdout(patient_output):
                show_week(
                    self.booking,
                    self.mhwp_id,
                    self.week,
                )

        self.assertIn(
            "* = Your appointment",
            patient_output.getvalue()
        )

        mhwp = AuthService(self.repo).login("mhwp1", "")
        mhwp_booking = BookingService(self.repo, mhwp)

        mhwp_output = io.StringIO()

        with patch("builtins.input", side_effect=["0"]):
            with redirect_stdout(mhwp_output):
                show_week(
                    mhwp_booking,
                    mhwp.user.id,
                    self.week,
                )

        self.assertNotIn(
            "* = Your appointment",
            mhwp_output.getvalue()
        )

    def test_invalid_date_rejected_before_hour_prompt(self):
        with patch("builtins.input", side_effect=[
            "31.02.2026", "0"
        ]) as mock_input:
            output = io.StringIO()

            with redirect_stdout(output):
                result = pick_slot(self.get_slots())

        self.assertEqual(result, "Q")
        self.assertIn("Invalid date", output.getvalue())
        self.assertEqual(mock_input.call_count, 2)

        for call in mock_input.call_args_list:
            self.assertNotIn(
                "Enter appointment hour", call.args[0]
            )

    def test_weekend_date_rejected_before_hour_prompt(self):
        saturday = self.week + timedelta(days=5)

        with patch("builtins.input", side_effect=[
            saturday.strftime("%d.%m.%Y"), "0"
        ]) as mock_input:
            output = io.StringIO()

            with redirect_stdout(output):
                result = pick_slot(self.get_slots())

        self.assertEqual(result, "Q")
        self.assertIn(
            "Appointments can only be booked Monday to Friday.",
            output.getvalue()
        )

        for call in mock_input.call_args_list:
            self.assertNotIn(
                "Enter appointment hour", call.args[0]
            )

    def test_outside_week_date_error_message(self):
        outside_date = self.week + timedelta(days=7)

        with patch("builtins.input", side_effect=[
            outside_date.strftime("%d.%m.%Y"), "0"
        ]):
            output = io.StringIO()

            with redirect_stdout(output):
                result = pick_slot(self.get_slots())

        self.assertEqual(result, "Q")
        self.assertIn(
            "This date is not in the displayed week.",
            output.getvalue()
        )

    def test_past_date_rejected_before_hour_prompt(self):
        past_week = self.week - timedelta(days=14)
        slots = self.booking.week_slots(
            self.mhwp_id, past_week
        )

        with patch("builtins.input", side_effect=[
            past_week.strftime("%d.%m.%Y"), "0"
        ]) as mock_input:
            output = io.StringIO()

            with redirect_stdout(output):
                result = pick_slot(slots)

        self.assertEqual(result, "Q")
        self.assertIn(
            "You cannot book an appointment in the past.",
            output.getvalue()
        )

        for call in mock_input.call_args_list:
            self.assertNotIn(
                "Enter appointment hour", call.args[0]
            )

if __name__ == "__main__":
    unittest.main()
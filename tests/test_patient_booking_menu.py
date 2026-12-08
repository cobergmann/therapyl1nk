import unittest
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock, patch

from app.cli import patient_menu


class TestPatientBookingMenu(unittest.TestCase):

    def test_appointment_menu_handlers_are_available(self):
        services = Mock()

        with patch.object(patient_menu, "_menu_loop") as menu_loop:
            patient_menu.appointments_menu_action(services)

        menu_loop.assert_called_once()

        title, actions, passed_services = menu_loop.call_args.args

        self.assertEqual(title, "APPOINTMENTS")
        self.assertIs(passed_services, services)

        for option in (1, 2, 3, 4):
            self.assertTrue(callable(actions[option][1]))

        self.assertIsNone(actions[0][1])

    def setUp(self):
        self.services = Mock()
        self.services.patient.user.id = 5
        self.now = datetime(2026, 12, 8, 9, 0)

        self.past = SimpleNamespace(
            id=1,
            start="2026-12-07T10:00",
            status="CONFIRMED",
        )

        self.future = SimpleNamespace(
            id=2,
            start="2026-12-09T11:00",
            status="CONFIRMED",
        )

        self.later = SimpleNamespace(
            id=3,
            start="2026-12-11T14:00",
            status="REQUESTED",
        )

        self.cancelled = SimpleNamespace(
            id=4,
            start="2026-12-10T13:00",
            status="CANCELLED",
        )

        self.services.booking.for_patient.return_value = [
            self.later,
            self.past,
            self.cancelled,
            self.future,
        ]

    def test_selection_excludes_past_and_cancelled_appointments(self):
        with patch.object(patient_menu, "datetime") as clock:
            clock.now.return_value = self.now

            with patch.object(
                patient_menu, "ask_int", return_value=1
            ) as ask:
                with patch("builtins.print"):
                    selected = patient_menu._select_appointment(
                        self.services
                    )

        self.assertIs(selected, self.future)

        ask.assert_called_once_with(
            "Select appointment [1-2, 0 to go back]: ",
            1,
            2,
        )

    def test_appointment_table_formatting_and_order(self):
        with patch.object(patient_menu, "datetime") as clock:
            clock.now.return_value = self.now

            with patch.object(patient_menu, "show_table") as table:
                with patch("builtins.print"):
                    patient_menu.list_appointments_action(
                        self.services
                    )

        self.assertEqual(table.call_count, 2)

        upcoming = table.call_args_list[0].args
        history = table.call_args_list[1].args

        headers = ["ID", "Date", "Time", "Status"]

        self.assertEqual(upcoming[0], headers)
        self.assertEqual(history[0], headers)

        self.assertEqual(upcoming[1], [
            [2, "09/12/2026", "11:00", "CONFIRMED"],
            [3, "11/12/2026", "14:00", "REQUESTED"],
        ])

        self.assertEqual(history[1], [
            [4, "10/12/2026", "13:00", "CANCELLED"],
            [1, "07/12/2026", "10:00", "CONFIRMED"],
        ])


if __name__ == "__main__":
    unittest.main()
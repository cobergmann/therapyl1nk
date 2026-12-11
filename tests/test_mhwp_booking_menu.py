import unittest
from datetime import datetime, date
from types import SimpleNamespace
from unittest.mock import Mock, patch

from app.cli import mhwp_menu
from app.cli import prompts


class TestMHWPBookingMenu(unittest.TestCase):

    def setUp(self):
        self.session = Mock()
        self.session.user.id = 2
        self.services = Mock()
        self.now = datetime(2026, 12, 8, 9, 0)

        self.past = SimpleNamespace(
            id=1,
            patient_id=5,
            start="2026-12-07T10:00",
            status="REQUESTED",
        )

        self.future = SimpleNamespace(
            id=2,
            patient_id=6,
            start="2026-12-09T11:00",
            status="REQUESTED",
        )

        self.later = SimpleNamespace(
            id=3,
            patient_id=7,
            start="2026-12-11T14:00",
            status="REQUESTED",
        )

        self.confirmed = SimpleNamespace(
            id=4,
            patient_id=5,
            start="2026-12-10T13:00",
            status="CONFIRMED",
        )

        self.cancelled = SimpleNamespace(
            id=5,
            patient_id=6,
            start="2026-12-10T15:00",
            status="CANCELLED",
        )

    def test_pending_requests_filtering_and_formatting(self):
        self.services.booking.pending_for_mhwp.return_value = [
            self.later,
            self.past,
            self.future,
        ]

        with patch.object(mhwp_menu, "datetime") as clock:
            clock.now.return_value = self.now

            with patch.object(prompts, "show_table") as table:
                with patch.object(
                    prompts,
                    "ask_int",
                    side_effect=[1, prompts.Back, 0],
                ):
                    with patch("builtins.print"):
                        mhwp_menu.action_requests(
                            self.session, self.services
                        )

        table.assert_called_once_with(
            ["No.", "Patient ID", "Date", "Time", "Status"],
            [
                [1, 6, "09/12/2026", "11:00", "REQUESTED"],
                [2, 7, "11/12/2026", "14:00", "REQUESTED"],
            ],
        )

        self.services.booking.confirm.assert_not_called()
        self.services.booking.cancel.assert_not_called()

    def test_mhwp_can_cancel_confirmed_appointment(self):
        self.services.booking.for_mhwp.return_value = [
            self.later,
            self.cancelled,
            self.confirmed,
            self.past,
            self.future,
        ]

        self.services.booking.cancel.return_value = SimpleNamespace(
            id=4,
            status="CANCELLED",
        )

        with patch.object(mhwp_menu, "datetime") as clock:
            clock.now.return_value = self.now

            with patch.object(prompts, "show_table") as table:
                with patch.object(
                    prompts,
                    "ask_int",
                    side_effect=[2, 2, 0],
                ):
                    with patch.object(
                        prompts, "ask_yes_no", return_value=True
                    ):
                        with patch("builtins.print"):
                            mhwp_menu.action_requests(
                                self.session, self.services
                            )

        table.assert_called_once_with(
            ["No.", "Patient ID", "Date", "Time", "Status"],
            [
                [1, 6, "09/12/2026", "11:00", "REQUESTED"],
                [2, 5, "10/12/2026", "13:00", "CONFIRMED"],
                [3, 7, "11/12/2026", "14:00", "REQUESTED"],
            ],
        )

        self.services.booking.cancel.assert_called_once_with(4)
        self.services.booking.confirm.assert_not_called()

    def test_weekly_appointments_display_patient_details(self):
        self.services.booking.for_mhwp.return_value = [
            self.later,
            self.confirmed,
            self.past,
            self.future,
        ]

        patients = {
            5: {"first_name": "Alice", "last_name": "Smith"},
            6: {"first_name": "Omar", "last_name": "Haddad"},
            7: {"first_name": "Carl", "last_name": "Wu"},
        }

        self.services.booking.repo.get.side_effect = (
            lambda collection, patient_id: patients.get(patient_id)
        )

        with patch.object(prompts, "show_table") as table:
            with patch("builtins.print"):
                mhwp_menu._show_weekly_appointments(
                    self.session,
                    self.services,
                    date(2026, 12, 7),
                )

        table.assert_called_once_with(
            ["Date", "Time", "Patient ID", "Patient", "Status"],
            [
                ["07/12/2026", "10:00", 5, "Alice Smith", "REQUESTED"],
                ["09/12/2026", "11:00", 6, "Omar Haddad", "REQUESTED"],
                ["10/12/2026", "13:00", 5, "Alice Smith", "CONFIRMED"],
                ["11/12/2026", "14:00", 7, "Carl Wu", "REQUESTED"],
            ],
        )

        self.services.booking.for_mhwp.assert_called_once_with(
            2, statuses=["REQUESTED", "CONFIRMED"]
        )

    def test_weekly_appointments_exclude_other_weeks(self):
        self.services.booking.for_mhwp.return_value = [
            self.future,
            self.confirmed,
        ]

        with patch.object(prompts, "show_table") as table:
            with patch.object(prompts, "info") as info:
                with patch("builtins.print"):
                    mhwp_menu._show_weekly_appointments(
                        self.session,
                        self.services,
                        date(2026, 12, 14),
                    )

        table.assert_not_called()

        info.assert_called_once_with(
            "No appointments scheduled for this week."
        )

    def test_weekly_appointments_handle_missing_patient(self):
        self.services.booking.for_mhwp.return_value = [
            self.confirmed
        ]

        self.services.booking.repo.get.return_value = None

        with patch.object(prompts, "show_table") as table:
            with patch("builtins.print"):
                mhwp_menu._show_weekly_appointments(
                    self.session,
                    self.services,
                    date(2026, 12, 7),
                )

        table.assert_called_once_with(
            ["Date", "Time", "Patient ID", "Patient", "Status"],
            [
                [
                    "10/12/2026",
                    "13:00",
                    5,
                    "Unknown patient",
                    "CONFIRMED",
                ],
            ],
        )

if __name__ == "__main__":
    unittest.main()
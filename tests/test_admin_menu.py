"""P2: admin menu prompts for allocation."""

import io
from contextlib import redirect_stdout
from datetime import datetime, timedelta
from unittest import mock

from app.cli.admin_menu import allocate_action
from app.cli.app import build_services
from app.models.appointment import Appointment
from app.utils.dates import datetime_to_str
from tests.base import RepoTestCase


class AllocateActionTests(RepoTestCase):
    def setUp(self):
        super().setUp()
        self.services = build_services(self.repo, self.login("admin"))
        self.patients = self.services.admin.list_patients()
        self.mhwps = self.services.admin.list_mhwps()

    def position(self, users, username):
        """The option number ask_choice gives this user, counting from 1."""
        for number, user in enumerate(users, start=1):
            if user.username == username:
                return str(number)
        raise AssertionError(f"{username} is not in the listing")

    def add_appointment(self, patient_id, mhwp_id):
        start = datetime.now() + timedelta(days=7)
        appointment = Appointment(
            patient_id=patient_id,
            mhwp_id=mhwp_id,
            start=datetime_to_str(start),
            end=datetime_to_str(start + timedelta(hours=1)),
        )
        return self.repo.add("appointments", appointment.to_dict())

    def run_allocate(self, answers):
        """Run the action against these answers; an extra prompt raises StopIteration."""
        output = io.StringIO()
        with (
            mock.patch("builtins.input", side_effect=answers),
            redirect_stdout(output),
        ):
            allocate_action(self.services)
        return output.getvalue()

    def test_first_allocation_does_not_warn_about_cancellations(self):
        self.assertIsNone(self.repo.get_user_by_username("patient8")["mhwp_id"])

        output = self.run_allocate(
            [
                self.position(self.patients, "patient8"),
                self.position(self.mhwps, "mhwp1"),
            ]
        )

        self.assertNotIn("will be cancelled", output)
        self.assertIn("is now assigned to Dr Ben Jones", output)
        self.assertEqual(
            self.repo.get_user_by_username("patient8")["mhwp_id"],
            self.repo.get_user_by_username("mhwp1")["id"],
        )

    def test_reallocation_warns_and_cancels_appointments(self):
        patient = self.repo.get_user_by_username("patient1")
        appointment_id = self.add_appointment(patient["id"], patient["mhwp_id"])

        output = self.run_allocate(
            [
                self.position(self.patients, "patient1"),
                "y",
                self.position(self.mhwps, "mhwp2"),
                "y",
            ]
        )

        self.assertIn("will be cancelled", output)
        self.assertIn("is now assigned to Dr Priya Shah", output)
        self.assertEqual(
            self.repo.get("appointments", appointment_id)["status"], "CANCELLED"
        )
        self.assertEqual(
            self.repo.get_user_by_username("patient1")["mhwp_id"],
            self.repo.get_user_by_username("mhwp2")["id"],
        )

    def test_declining_the_reallocation_changes_nothing(self):
        patient = self.repo.get_user_by_username("patient1")
        appointment_id = self.add_appointment(patient["id"], patient["mhwp_id"])

        self.run_allocate(
            [
                self.position(self.patients, "patient1"),
                "y",
                self.position(self.mhwps, "mhwp2"),
                "n",
            ]
        )

        self.assertEqual(
            self.repo.get("appointments", appointment_id)["status"], "REQUESTED"
        )
        self.assertEqual(
            self.repo.get_user_by_username("patient1")["mhwp_id"], patient["mhwp_id"]
        )

    def test_choosing_the_current_mhwp_changes_nothing(self):
        patient = self.repo.get_user_by_username("patient1")
        appointment_id = self.add_appointment(patient["id"], patient["mhwp_id"])

        output = self.run_allocate(
            [
                self.position(self.patients, "patient1"),
                "y",
                self.position(self.mhwps, "mhwp1"),
            ]
        )

        self.assertIn("is already assigned to Dr Ben Jones", output)
        self.assertEqual(
            self.repo.get("appointments", appointment_id)["status"], "REQUESTED"
        )

    def test_declining_the_already_assigned_prompt_returns(self):
        patient = self.repo.get_user_by_username("patient1")

        self.run_allocate([self.position(self.patients, "patient1"), "n"])

        self.assertEqual(
            self.repo.get_user_by_username("patient1")["mhwp_id"], patient["mhwp_id"]
        )

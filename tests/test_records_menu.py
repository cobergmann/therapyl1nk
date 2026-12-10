import io
from contextlib import redirect_stdout
from unittest import mock

from app.cli.records_menu import _patient_record_menu, _show_record
from app.services.assessment import AssessmentService
from app.services.mhwp import MHWPService
from tests.base import RepoTestCase


class RecordsMenuTests(RepoTestCase):
    def setUp(self):
        super().setUp()
        self.session = self.login("mhwp1")
        self.service = MHWPService(self.repo, self.session)
        self.patient = self.repo.get_user_by_username("patient1")

    def test_menu_saves_conditions_and_adds_a_note(self):
        output = io.StringIO()
        with (
            mock.patch(
                "builtins.input",
                # "" answers the pause() after each save
                side_effect=[
                    "1",
                    "1,2",
                    "",
                    "2",
                    "Follow-up planned.",
                    "",
                    "",
                    "0",
                ],
            ),
            redirect_stdout(output),
        ):
            _patient_record_menu(self.service, self.patient["id"])

        updated = self.repo.get("users", self.patient["id"])
        self.assertEqual(updated["conditions"], ["Anxiety", "Depression"])
        self.assertEqual(updated["notes"][-1]["text"], "Follow-up planned.")
        self.assertIn("Conditions saved.", output.getvalue())
        self.assertIn("Note added.", output.getvalue())

    def test_record_displays_reliable_questionnaire_change(self):
        assessments = AssessmentService(self.repo, self.login("patient1"))
        assessments.take("PHQ9", [2] * 9)
        assessments.take("PHQ9", [1] * 9)
        output = io.StringIO()

        with redirect_stdout(output):
            _show_record(self.service.record(self.patient["id"]))

        self.assertIn("Reliable improvement", output.getvalue())
        self.assertIn("PHQ-9", output.getvalue())

    def test_menu_adds_to_existing_conditions_and_shows_all(self):
        self.service.set_conditions(self.patient["id"], ["Anxiety"])
        output = io.StringIO()
        with (
            # "" answers the pause() after the conditions are saved
            mock.patch("builtins.input", side_effect=["1", "2", "", "0"]),
            redirect_stdout(output),
        ):
            _patient_record_menu(self.service, self.patient["id"])

        updated = self.repo.get("users", self.patient["id"])
        self.assertEqual(updated["conditions"], ["Anxiety", "Depression"])
        self.assertIn("Conditions: Anxiety, Depression", output.getvalue())

    def test_menu_rejects_out_of_range_condition_without_clearing_list(self):
        self.service.set_conditions(self.patient["id"], ["Anxiety"])
        output = io.StringIO()
        with (
            # "" answers the pause() after the conditions are saved
            mock.patch("builtins.input", side_effect=["1", "11", "2", "", "0"]),
            redirect_stdout(output),
        ):
            _patient_record_menu(self.service, self.patient["id"])

        updated = self.repo.get("users", self.patient["id"])
        self.assertEqual(updated["conditions"], ["Anxiety", "Depression"])
        self.assertIn("Please enter a number between 1 and 10", output.getvalue())

    def test_menu_condition_prompt_allows_zero_to_go_back(self):
        self.service.set_conditions(self.patient["id"], ["Anxiety"])
        output = io.StringIO()
        with (
            mock.patch("builtins.input", side_effect=["1", "0", "0"]) as input_mock,
            redirect_stdout(output),
        ):
            _patient_record_menu(self.service, self.patient["id"])

        updated = self.repo.get("users", self.patient["id"])
        self.assertEqual(updated["conditions"], ["Anxiety"])
        condition_prompt = input_mock.call_args_list[1].args[0]
        self.assertIn("or 0 to go back with no action", condition_prompt)
        self.assertNotIn("Conditions saved.", output.getvalue())

    def test_disabled_user_is_shown_read_only_menu(self):
        self.session.user.is_disabled = True
        output = io.StringIO()
        with (
            mock.patch("builtins.input", side_effect=["0"]),
            redirect_stdout(output),
        ):
            _patient_record_menu(self.service, self.patient["id"])

        self.assertIn("PATIENT RECORD", output.getvalue())
        self.assertIn("0 Back", output.getvalue())
        self.assertIn("Read-only", output.getvalue())
        self.assertNotIn("Set conditions", output.getvalue())
        self.assertNotIn("Add note", output.getvalue())

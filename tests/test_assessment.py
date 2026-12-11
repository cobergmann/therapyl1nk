import io
from contextlib import redirect_stdout
from email import message_from_bytes
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from app.cli.assessment_menu import run as run_assessment_menu
from app.models.assessment import Assessment
from app.services.assessment import (
    AssessmentService,
    load_questionnaires,
    reliable_changes,
    score,
)
from app.services.email import EmailService
from app.services.mhwp import MHWPService
from app.services.patient import PatientService
from app.utils.constants import CRISIS_TEXT
from app.utils.errors import DataFileError, PermissionDenied, ValidationError
from tests.base import RepoTestCase


def answers_for(kind: str, total: int) -> list[int]:
    count = 9 if kind == "PHQ9" else 7
    answers = [0] * count
    remaining = total
    for index in range(count):
        answers[index] = min(3, remaining)
        remaining -= answers[index]
    return answers


def recorded_assessment(
    assessment_id: int, kind: str, total: int, taken_at: str
) -> Assessment:
    answers = answers_for(kind, total)
    return Assessment(
        assessment_id,
        patient_id=5,
        kind=kind,
        answers=answers,
        total=total,
        band=score(kind, answers)[1],
        taken_at=taken_at,
    )


class QuestionnaireScoringTests(RepoTestCase):
    def test_definitions_include_expected_question_counts_and_disclaimers(self):
        questionnaires = load_questionnaires()

        self.assertEqual(len(questionnaires["PHQ9"]["questions"]), 9)
        self.assertEqual(len(questionnaires["GAD7"]["questions"]), 7)
        self.assertIn("not a diagnosis", questionnaires["PHQ9"]["disclaimer"].lower())
        self.assertIn("not a diagnosis", questionnaires["GAD7"]["disclaimer"].lower())

    def test_every_score_band_boundary_is_scored_correctly(self):
        questionnaires = load_questionnaires()
        for kind, questionnaire in questionnaires.items():
            for band in questionnaire["bands"]:
                for total in {band["min"], band["max"]}:
                    with self.subTest(kind=kind, total=total):
                        self.assertEqual(
                            score(kind, answers_for(kind, total)),
                            (total, band["label"]),
                        )

    def test_scores_zero_and_maximum(self):
        self.assertEqual(score("PHQ9", [0] * 9), (0, "minimal"))
        self.assertEqual(score("PHQ9", [3] * 9), (27, "severe"))
        self.assertEqual(score("GAD7", [0] * 7), (0, "minimal"))
        self.assertEqual(score("GAD7", [3] * 7), (21, "severe"))

    def test_invalid_kind_and_answer_shapes_are_rejected(self):
        cases = (
            ("UNKNOWN", [0] * 9),
            ("PHQ9", [0] * 8),
            ("GAD7", [0] * 8),
            ("PHQ9", [0] * 8 + [4]),
            ("GAD7", [0] * 6 + [True]),
        )
        for kind, answers in cases:
            with self.subTest(kind=kind, answers=answers):
                with self.assertRaises(ValidationError):
                    score(kind, answers)

    def test_reliable_change_uses_thresholds_and_first_and_latest_scores(self):
        assessments = [
            recorded_assessment(3, "PHQ9", 14, "2026-03-01T10:00"),
            recorded_assessment(2, "PHQ9", 14, "2026-02-01T10:00"),
            recorded_assessment(1, "PHQ9", 20, "2026-01-01T10:00"),
            recorded_assessment(5, "GAD7", 10, "2026-03-01T10:00"),
            recorded_assessment(4, "GAD7", 6, "2026-01-01T10:00"),
        ]

        results = reliable_changes(assessments)

        self.assertEqual(results[0]["change"], -6)
        self.assertEqual(results[0]["outcome"], "Reliable improvement")
        self.assertEqual(results[1]["change"], 4)
        self.assertEqual(results[1]["outcome"], "Reliable deterioration")

    def test_reliable_change_reports_small_changes_and_insufficient_history(self):
        assessments = [
            recorded_assessment(1, "PHQ9", 15, "2026-01-01T10:00"),
            recorded_assessment(2, "PHQ9", 10, "2026-02-01T10:00"),
            recorded_assessment(3, "GAD7", 8, "2026-03-01T10:00"),
        ]

        results = reliable_changes(assessments)

        self.assertEqual(results[0]["outcome"], "No reliable change")
        self.assertEqual(results[1]["outcome"], "Need 2 scores (1 found)")


class AssessmentServiceTests(RepoTestCase):
    def setUp(self):
        super().setUp()
        self.patient_session = self.login("patient1")
        self.patient_service = AssessmentService(self.repo, self.patient_session)
        self.patient_id = self.patient_session.user.id

    def test_take_persists_assessment_and_returns_model(self):
        with mock.patch(
            "app.services.assessment.now_str",
            return_value="2026-11-30T12:00",
        ):
            assessment = self.patient_service.take("PHQ9", [1] * 9)

        self.assertIsInstance(assessment, Assessment)
        self.assertEqual((assessment.total, assessment.band), (9, "mild"))
        self.assertEqual(assessment.taken_at, "2026-11-30T12:00")
        saved = self.repo.get("assessments", assessment.id)
        self.assertEqual(saved, assessment.to_dict())

    def test_history_is_newest_first_and_can_be_filtered(self):
        with mock.patch(
            "app.services.assessment.now_str",
            side_effect=["2026-11-28T12:00", "2026-11-30T12:00"],
        ):
            older = self.patient_service.take("PHQ9", [0] * 9)
            newer = self.patient_service.take("GAD7", [1] * 7)

        history = self.patient_service.history(self.patient_id)
        self.assertEqual([item.id for item in history], [newer.id, older.id])
        self.assertEqual(
            [item.id for item in self.patient_service.history(self.patient_id, "PHQ9")],
            [older.id],
        )

    def test_patient_cannot_read_another_patients_history(self):
        other_patient = self.repo.get_user_by_username("patient2")

        with self.assertRaises(PermissionDenied):
            self.patient_service.history(other_patient["id"])

    def test_assigned_mhwp_can_read_history_but_another_mhwp_cannot(self):
        self.patient_service.take("GAD7", [2] * 7)
        mhwp_service = AssessmentService(self.repo, self.login("mhwp1"))
        other_mhwp_service = AssessmentService(self.repo, self.login("mhwp2"))

        self.assertEqual(len(mhwp_service.history(self.patient_id)), 1)
        with self.assertRaises(PermissionDenied):
            other_mhwp_service.history(self.patient_id)

    def test_disabled_patient_can_read_history_but_cannot_submit(self):
        self.patient_session.user.is_disabled = True
        self.assertEqual(self.patient_service.history(self.patient_id), [])

        with self.assertRaises(PermissionDenied):
            self.patient_service.take("PHQ9", [0] * 9)

    def test_admin_cannot_create_assessment_service(self):
        with self.assertRaises(PermissionDenied):
            AssessmentService(self.repo, self.login("admin"))

    def test_invalid_saved_assessment_is_reported_as_data_error(self):
        record = {
            "id": 1,
            "patient_id": self.patient_id,
            "kind": "PHQ9",
            "answers": [0] * 9,
            "total": 1,
            "band": "minimal",
            "taken_at": "2026-11-30T12:00",
        }

        with self.assertRaises(DataFileError):
            Assessment.from_dict(record)

    def test_history_rejects_a_saved_band_that_does_not_match_the_answers(self):
        assessment = self.patient_service.take("PHQ9", [1] * 9)
        record = assessment.to_dict()
        record["band"] = "severe"
        self.repo.update("assessments", record)

        with self.assertRaises(DataFileError):
            self.patient_service.history(self.patient_id)

    def test_mhwp_record_includes_validated_assessment_history(self):
        assessment = self.patient_service.take("GAD7", [1] * 7)
        record = MHWPService(self.repo, self.login("mhwp1")).record(self.patient_id)

        self.assertEqual(record["assessments"], [assessment.to_dict()])


class AssessmentMenuTests(RepoTestCase):
    def _services(self, session):
        email_service = EmailService(
            self.repo,
            Path(self.tmp.name) / "config.json",
            Path(self.tmp.name) / "outbox",
        )
        return SimpleNamespace(
            assessment=AssessmentService(self.repo, session),
            patient=PatientService(self.repo, session, email_service),
        )

    def test_disabled_patient_cannot_start_either_questionnaire(self):
        session = self.login("patient1")
        session.user.is_disabled = True
        service = AssessmentService(self.repo, session)
        output = io.StringIO()

        with (
            mock.patch("builtins.input", side_effect=["1", "2", "0"]),
            redirect_stdout(output),
        ):
            run_assessment_menu(type("Services", (), {"assessment": service})())

        displayed = output.getvalue()
        self.assertEqual(
            displayed.count("Your account is disabled. You cannot change anything."),
            2,
        )
        self.assertNotIn(
            load_questionnaires()["PHQ9"]["questions"][0], displayed
        )
        self.assertNotIn(
            load_questionnaires()["GAD7"]["questions"][0], displayed
        )
        self.assertEqual(
            self.repo.find("assessments", patient_id=session.user.id),
            [],
        )

    def test_patient_can_go_back_and_change_an_answer(self):
        session = self.login("patient1")
        services = self._services(session)
        output = io.StringIO()
        responses = ["1", "1", "0", "2"] + ["2"] * 8 + ["0", "0"]

        with (
            mock.patch("builtins.input", side_effect=responses),
            redirect_stdout(output),
        ):
            run_assessment_menu(services)

        saved = self.repo.find("assessments", patient_id=session.user.id)
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]["answers"], [1] * 9)
        self.assertEqual(saved[0]["answers"][0], 1)
        self.assertIn("Current answer: 1", output.getvalue())

    def test_patient_can_complete_questionnaire_and_view_result(self):
        session = self.login("patient1")
        services = self._services(session)
        output = io.StringIO()
        responses = ["1"] + ["2"] * 9 + ["0"]

        with (
            mock.patch("builtins.input", side_effect=responses),
            redirect_stdout(output),
        ):
            run_assessment_menu(services)

        saved = self.repo.find("assessments", patient_id=session.user.id)
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]["total"], 9)
        self.assertEqual(saved[0]["band"], "mild")
        self.assertIn("Score: 9 (mild)", output.getvalue())
        self.assertIn("not a diagnosis", output.getvalue().lower())
        self.assertIn(CRISIS_TEXT, output.getvalue())
        self.assertIn("MHWP could not be notified", output.getvalue())
        self.assertTrue(
            all(
                question in output.getvalue()
                for question in load_questionnaires()["PHQ9"]["questions"]
            )
        )

    def test_phq9_question_nine_responses_two_to_four_show_crisis_and_alert_mhwp(self):
        session = self.login("patient1")
        services = self._services(session)

        for response in (2, 3, 4):
            output = io.StringIO()
            responses = ["1"] + ["1"] * 8 + [str(response), "0", "0"]

            with (
                mock.patch("builtins.input", side_effect=responses),
                redirect_stdout(output),
            ):
                run_assessment_menu(services)

            self.assertIn(CRISIS_TEXT, output.getvalue())
            self.assertIn("MHWP could not be notified", output.getvalue())

        email_log = self.repo.get_all("email_log")
        self.assertEqual(len(email_log), 3)
        self.assertTrue(
            all(entry["to"] == "ben.jones@example.com" for entry in email_log)
        )
        messages = [
            " ".join(
                message_from_bytes(message.read_bytes())
                .get_payload(decode=True)
                .decode("utf-8")
                .split()
            )
            for message in (Path(self.tmp.name) / "outbox").glob("email-*.eml")
        ]
        for response in (2, 3, 4):
            self.assertTrue(
                any(
                    f"response of {response} out of 4 to question 9" in message
                    for message in messages
                )
            )

    def test_phq9_question_nine_response_one_does_not_trigger_crisis_alert(self):
        session = self.login("patient1")
        services = self._services(session)
        output = io.StringIO()
        responses = ["1"] + ["1"] * 9 + ["0", "0"]

        with (
            mock.patch("builtins.input", side_effect=responses),
            redirect_stdout(output),
        ):
            run_assessment_menu(services)

        self.assertNotIn(CRISIS_TEXT, output.getvalue())
        self.assertEqual(self.repo.get_all("email_log"), [])

    def test_patient_can_view_assessment_history(self):
        session = self.login("patient1")
        service = AssessmentService(self.repo, session)
        service.take("GAD7", [1] * 7)
        output = io.StringIO()

        with (
            mock.patch("builtins.input", side_effect=["3", "0"]),
            redirect_stdout(output),
        ):
            run_assessment_menu(type("Services", (), {"assessment": service})())

        self.assertIn("Anxiety questionnaire (GAD-7)", output.getvalue())
        self.assertIn("mild", output.getvalue())
        self.assertIn("Need 2 scores (1 found)", output.getvalue())

    def test_patient_history_displays_reliable_change_for_each_measure(self):
        session = self.login("patient1")
        service = AssessmentService(self.repo, session)
        with mock.patch(
            "app.services.assessment.now_str",
            side_effect=[
                "2026-01-01T10:00",
                "2026-02-01T10:00",
                "2026-01-01T11:00",
                "2026-02-01T11:00",
            ],
        ):
            service.take("PHQ9", answers_for("PHQ9", 18))
            service.take("PHQ9", answers_for("PHQ9", 12))
            service.take("GAD7", answers_for("GAD7", 5))
            service.take("GAD7", answers_for("GAD7", 9))
        output = io.StringIO()

        with (
            mock.patch("builtins.input", side_effect=["3", "0"]),
            redirect_stdout(output),
        ):
            run_assessment_menu(type("Services", (), {"assessment": service})())

        displayed = output.getvalue()
        self.assertIn("Reliable improvement", displayed)
        self.assertIn("Reliable deterioration", displayed)
        self.assertIn("6 points", displayed)
        self.assertIn("4 points", displayed)

    def test_patient_sees_all_full_gad7_questions_when_completing_it(self):
        session = self.login("patient1")
        service = AssessmentService(self.repo, session)
        output = io.StringIO()

        with (
            mock.patch("builtins.input", side_effect=["2"] + ["1"] * 7 + ["0"]),
            redirect_stdout(output),
        ):
            run_assessment_menu(type("Services", (), {"assessment": service})())

        displayed = output.getvalue()
        self.assertTrue(
            all(
                question in displayed
                for question in load_questionnaires()["GAD7"]["questions"]
            )
        )

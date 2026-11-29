import json
from pathlib import Path
from unittest.mock import patch

from app.models.appointment import Appointment
from app.models.user import MHWP, Patient
from app.services.email import EmailService
from app.storage.repository import Repository
from app.utils.errors import DataFileError
from tests.base import RepoTestCase


class EmailServiceTests(RepoTestCase):
    def setUp(self):
        super().setUp()
        self.config_path = Path(self.tmp.name) / "config.json"
        self.outbox_dir = Path(self.tmp.name) / "outbox"
        self.email = EmailService(self.repo, self.config_path, self.outbox_dir)

    def write_config(self):
        self.config_path.write_text(
            json.dumps(
                {
                    "host": "smtp.example.com",
                    "port": 587,
                    "username": "sender@example.com",
                    "password": "test-only-password",
                    "from_email": "sender@example.com",
                }
            ),
            encoding="utf-8",
        )

    def test_unconfigured_smtp_writes_message_to_outbox_and_logs_attempt(self):
        status = self.email.send(
            "alice.smith@example.com",
            "Appointment confirmed",
            "Appointment details",
        )

        self.assertEqual(status, "outbox")
        messages = list(self.outbox_dir.glob("*.eml"))
        self.assertEqual(len(messages), 1)
        self.assertIn("Appointment confirmed", messages[0].read_text(encoding="utf-8"))
        log = self.repo.get_all("email_log")[0]
        self.assertEqual(log["status"], "outbox")
        self.assertEqual(log["to"], "alice.smith@example.com")
        self.assertEqual(log["outbox_file"], messages[0].name)

    def test_configured_smtp_sends_and_logs_success(self):
        self.write_config()

        with patch.object(self.email, "_send_smtp") as send_smtp:
            status = self.email.send(
                "alice.smith@example.com", "Appointment confirmed", "Details"
            )

        self.assertEqual(status, "sent")
        send_smtp.assert_called_once()
        self.assertEqual(self.repo.get_all("email_log")[0]["status"], "sent")
        self.assertFalse(self.outbox_dir.exists())

    def test_smtp_uses_starttls_authentication_and_message_headers(self):
        with patch("app.services.email.smtplib.SMTP") as smtp:
            connection = smtp.return_value.__enter__.return_value
            self.email._send_smtp(
                "alice.smith@example.com",
                "Appointment confirmed",
                "Details",
                {
                    "host": "smtp.example.com",
                    "port": 587,
                    "username": "sender@example.com",
                    "password": "test-only-password",
                    "from_email": "sender@example.com",
                },
            )

        smtp.assert_called_once_with("smtp.example.com", 587, timeout=15)
        connection.starttls.assert_called_once()
        connection.login.assert_called_once_with(
            "sender@example.com", "test-only-password"
        )
        message = connection.send_message.call_args.args[0]
        self.assertEqual(message["To"], "alice.smith@example.com")
        self.assertEqual(message["From"], "sender@example.com")
        self.assertEqual(message["Subject"], "Appointment confirmed")

    def test_smtp_failure_falls_back_to_outbox(self):
        self.write_config()

        with patch.object(self.email, "_send_smtp", side_effect=OSError("offline")):
            status = self.email.send(
                "alice.smith@example.com", "Appointment confirmed", "Details"
            )

        self.assertEqual(status, "outbox")
        self.assertEqual(len(list(self.outbox_dir.glob("*.eml"))), 1)
        log = self.repo.get_all("email_log")[0]
        self.assertEqual(log["status"], "outbox")
        self.assertIn("offline", log["detail"])

    def test_partial_configuration_is_reported_instead_of_silently_ignored(self):
        self.config_path.write_text(
            json.dumps({"host": "smtp.example.com"}), encoding="utf-8"
        )

        with self.assertRaises(DataFileError):
            self.email.send(
                "alice.smith@example.com", "Appointment confirmed", "Details"
            )

        self.assertEqual(self.repo.get_all("email_log"), [])
        self.assertFalse(self.outbox_dir.exists())

    def test_appointment_notification_targets_both_parties(self):
        patient_data = self.repo.get_user_by_username("patient1")
        mhwp_data = self.repo.get_user_by_username("mhwp1")
        patient = Patient.from_dict(patient_data)
        mhwp = MHWP.from_dict(mhwp_data)
        appointment = Appointment(
            patient_id=patient.id,
            mhwp_id=mhwp.id,
            start="2026-12-01T10:00",
            end="2026-12-01T11:00",
            status="CONFIRMED",
            appointment_id=1,
        )

        with patch.object(self.email, "send", return_value="sent") as send:
            statuses = self.email.notify_appointment(
                appointment, "confirmed", patient, mhwp
            )

        self.assertEqual(statuses, ["sent", "sent"])
        self.assertEqual(
            [call.args[0] for call in send.call_args_list],
            [patient.email, mhwp.email],
        )


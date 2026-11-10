"""P6: P-f email notifications (services/email.py). No real email is sent here."""

import json
import tempfile
from pathlib import Path
from unittest import mock

from app.models.appointment import Appointment
from app.services.email import EmailService
from app.utils.constants import Collection, EmailStatus, Event
from tests.base import ServiceTestCase, todo


class TestEmailService(ServiceTestCase):
    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.outbox = self.folder / "outbox"
        self.email = EmailService(self.repo, self.folder / "no-config.json", self.outbox)

    @todo("P6")
    def test_without_config_the_email_goes_to_the_outbox(self):
        status = self.email.send("alice.smith@example.com", "Appointment confirmed", "See you then.")
        self.assertEqual(status, EmailStatus.OUTBOX)
        files = list(self.outbox.iterdir())
        self.assertEqual(len(files), 1)
        self.assertIn("Appointment confirmed", files[0].read_text(encoding="utf-8"))
        last = self.repo.list(Collection.EMAIL_LOG)[-1]
        self.assertEqual((last["to"], last["status"]), ("alice.smith@example.com", EmailStatus.OUTBOX))

    @todo("P6")
    def test_send_never_raises(self):
        config = self.folder / "config.json"
        config.write_text(json.dumps({"smtp_host": "smtp.invalid", "smtp_port": 465, "username": "x",
                                      "app_password": "y", "sender_name": "TherapyLink"}),
                          encoding="utf-8")
        email = EmailService(self.repo, config, self.outbox)
        with mock.patch("smtplib.SMTP_SSL", side_effect=OSError("no network")):
            self.assertEqual(email.send("a@example.com", "Hi", "Body"), EmailStatus.OUTBOX)
        self.assertTrue(self.repo.list(Collection.EMAIL_LOG)[-1]["error"])

    @todo("P6")
    def test_notify_appointment_emails_the_patient_then_the_mhwp(self):
        appt = Appointment.from_dict(self.repo.find_one(Collection.APPOINTMENTS, mhwp_id=self.user_id("mhwp1")))
        self.assertEqual(self.email.notify_appointment(appt, Event.CONFIRMED),
                         [EmailStatus.OUTBOX, EmailStatus.OUTBOX])
        patient = self.repo.get(Collection.USERS, appt.patient_id)
        log = self.repo.list(Collection.EMAIL_LOG)
        self.assertEqual([entry["to"] for entry in log[-2:]], [patient["email"], "ben.jones@example.com"])

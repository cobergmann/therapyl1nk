from datetime import datetime, timedelta
from pathlib import Path

from app.services.booking import BookingService
from app.services.email import EmailService
from tests.base import RepoTestCase


class BookingNotificationTests(RepoTestCase):
    def setUp(self):
        super().setUp()

        # clear seeded appointments to keep tests isolated
        self.repo._save("appointments", [])

        self.email = EmailService(
            self.repo,
            Path(self.tmp.name) / "config.json",
            Path(self.tmp.name) / "outbox",
        )
        self.patient_session = self.login("patient1")
        self.mhwp_session = self.login("mhwp1")
        self.patient_booking = BookingService(
            self.repo, self.patient_session, self.email
        )
        self.mhwp_booking = BookingService(self.repo, self.mhwp_session, self.email)

    @staticmethod
    def future_slot(days: int = 2) -> datetime:
        now = datetime.now()
        days_to_next_b_day = days
        while (now + timedelta(days_to_next_b_day)).weekday() > 4:
            days_to_next_b_day += 1
        return (now + timedelta(days=days_to_next_b_day)).replace(
            hour=10, minute=0, second=0, microsecond=0
        )

    def create_request(self):
        return self.patient_booking.request(
            self.patient_session.user.mhwp_id, self.future_slot()
        )

    def test_confirmation_sends_to_patient_and_mhwp_after_saving_status(self):
        appointment = self.create_request()

        confirmed = self.mhwp_booking.confirm(appointment.id)

        self.assertEqual(confirmed.status, "CONFIRMED")
        self.assertEqual(
            self.repo.get("appointments", appointment.id)["status"], "CONFIRMED"
        )
        logs = self.repo.get_all("email_log")
        self.assertEqual(
            [entry["to"] for entry in logs],
            ["alice.smith@example.com", "ben.jones@example.com"],
        )
        self.assertEqual([entry["status"] for entry in logs], ["outbox", "outbox"])
        self.assertEqual(
            self.mhwp_booking.last_notification_statuses, ["outbox", "outbox"]
        )
        self.assertEqual(
            [entry["actor"] for entry in self.repo.get_all("audit_log")[-3:]],
            ["Ben Jones (mhwp1)"] * 3,
        )

    def test_cancellation_by_patient_notifies_both_parties(self):
        appointment = self.create_request()

        cancelled = self.patient_booking.cancel(appointment.id, "Schedule change")

        self.assertEqual(cancelled.status, "CANCELLED")
        self.assertEqual(len(self.repo.get_all("email_log")), 2)
        self.assertEqual(
            {entry["to"] for entry in self.repo.get_all("email_log")},
            {"alice.smith@example.com", "ben.jones@example.com"},
        )

    def test_cancellation_by_mhwp_notifies_both_parties(self):
        appointment = self.create_request()

        cancelled = self.mhwp_booking.cancel(appointment.id, "Practitioner unavailable")

        self.assertEqual(cancelled.status, "CANCELLED")
        self.assertEqual(len(self.repo.get_all("email_log")), 2)
        self.assertEqual(
            {entry["to"] for entry in self.repo.get_all("email_log")},
            {"alice.smith@example.com", "ben.jones@example.com"},
        )

    def test_reschedule_sends_one_notification_to_each_party_with_both_times(self):
        appointment = self.create_request()
        new_start = self.future_slot() + timedelta(hours=1)

        rescheduled = self.patient_booking.reschedule(appointment.id, new_start)

        old_record = self.repo.get("appointments", appointment.id)
        self.assertEqual(old_record["status"], "CANCELLED")
        self.assertEqual(rescheduled.status, "REQUESTED")
        self.assertEqual(len(self.repo.get_all("email_log")), 2)
        outbox_messages = list((Path(self.tmp.name) / "outbox").glob("*.eml"))
        self.assertEqual(len(outbox_messages), 2)
        for message in outbox_messages:
            contents = message.read_text(encoding="utf-8")
            self.assertIn("Previous time:", contents)
            self.assertIn("New time:", contents)

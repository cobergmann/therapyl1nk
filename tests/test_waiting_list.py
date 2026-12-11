import io
from contextlib import redirect_stdout
from datetime import date, datetime, time, timedelta
from pathlib import Path
from unittest.mock import patch

from app.cli.app import build_services
from app.cli.patient_menu import run
from app.models.appointment import Appointment
from app.services.admin import AdminService
from app.services.booking import BookingService
from app.services.email import EmailService
from app.utils.dates import human
from app.utils.errors import DataFileError, InvalidState, PermissionDenied
from tests.base import RepoTestCase


class TestWaitingList(RepoTestCase):
    def setUp(self):
        super().setUp()
        root = Path(self.tmp.name)
        self.email = EmailService(self.repo, root / "config.json", root / "outbox")
        tomorrow = date.today() + timedelta(days=1)
        monday = tomorrow + timedelta(days=(-tomorrow.weekday()) % 7)
        self.start = datetime.combine(monday, time(16))

    def booking(self, username: str) -> BookingService:
        return BookingService(self.repo, self.login(username), self.email)

    def test_join_and_leave_in_the_patient_menu(self):
        services = build_services(self.repo, self.login("patient1"))
        output = io.StringIO()
        answers = ["8", "1", "1", "2", "0", "0"]
        with patch("builtins.input", side_effect=answers), redirect_stdout(output):
            run(services)

        self.assertIn("7 Appointments", output.getvalue())
        self.assertIn("8 Waiting list", output.getvalue())
        self.assertIn("You joined your MHWP's waiting list.", output.getvalue())
        self.assertIn("You are already on the waiting list.", output.getvalue())
        self.assertIn("You left the waiting list.", output.getvalue())
        self.assertEqual(self.repo.get_all("waiting_list"), [])
        entries = self.repo.get_all("audit_log")
        self.assertEqual([entry["operation"] for entry in entries], ["add", "delete"])
        self.assertTrue(all(entry["actor"] == "Alice Smith (patient1)" for entry in entries))

    def test_only_patients_with_an_assigned_mhwp_can_join(self):
        with self.assertRaises(InvalidState):
            self.booking("patient8").join_waiting_list()
        with self.assertRaises(PermissionDenied):
            self.booking("mhwp1").join_waiting_list()
        self.assertEqual(self.repo.get_all("waiting_list"), [])

    def test_cancelling_notifies_eligible_patients_in_join_order(self):
        alice = self.booking("patient1")
        for username in ("patient1", "patient4", "patient3", "patient2"):
            self.booking(username).join_waiting_list()
        for offset, recipient in enumerate(("carl.wu@example.com", "omar.haddad@example.com")):
            appointment = alice.request(alice.user.mhwp_id, self.start + timedelta(days=offset))
            alice.cancel(appointment.id, "Original patient's private reason")
            offers = self.repo.find("email_log", subject="TherapyLink appointment slot available")
            self.assertEqual(len(offers), offset + 1)
            self.assertEqual(offers[-1]["to"], recipient)
            self.assertEqual(offers[-1]["status"], "outbox")
            copy = self.email.outbox_dir / offers[-1]["outbox_file"]
            self.assertNotIn("private reason", copy.read_text())
            self.assertEqual(
                self.repo.get("appointments", appointment.id)["status"], Appointment.CANCELLED
            )
        self.assertEqual(
            [entry["patient_id"] for entry in self.repo.get_all("waiting_list")],
            [alice.user.id, self.login("patient4").user.id],
        )

    def test_rejected_past_cancellation_leaves_waiting_list_unchanged(self):
        alice = self.booking("patient1")
        self.booking("patient2").join_waiting_list()
        appointment = Appointment(
            alice.user.id, alice.user.mhwp_id, "2020-01-06T10:00", "2020-01-06T11:00"
        )
        appointment_id = self.repo.add("appointments", appointment.to_dict())

        with self.assertRaisesRegex(InvalidState, "Cannot cancel a past appointment"):
            alice.cancel(appointment_id)

        self.assertEqual(self.repo.get("appointments", appointment_id)["status"], Appointment.REQUESTED)
        self.assertEqual(self.repo.get_all("email_log"), [])
        self.assertEqual(len(self.repo.get_all("waiting_list")), 1)

    def test_rescheduling_offers_the_old_slot(self):
        alice = self.booking("patient1")
        self.booking("patient2").join_waiting_list()
        old = alice.request(alice.user.mhwp_id, self.start)

        new = alice.reschedule(old.id, self.start + timedelta(days=1))

        self.assertEqual(self.repo.get("appointments", old.id)["status"], Appointment.CANCELLED)
        self.assertEqual(new.status, Appointment.REQUESTED)
        offers = self.repo.find("email_log", subject="TherapyLink appointment slot available")
        self.assertEqual([offer["to"] for offer in offers], ["omar.haddad@example.com"])
        copy = self.email.outbox_dir / offers[0]["outbox_file"]
        self.assertIn(human(self.start), copy.read_text())
        self.assertEqual(self.repo.get_all("waiting_list"), [])

    def test_waiting_list_remains_if_an_offer_cannot_be_saved(self):
        alice = self.booking("patient1")
        self.booking("patient2").join_waiting_list()
        appointment = alice.request(alice.user.mhwp_id, self.start)

        output = io.StringIO()
        with (patch.object(alice, "_notify"),
              patch.object(self.email, "send", side_effect=DataFileError("Outbox failed.")),
              redirect_stdout(output)):
            cancelled = alice.cancel(appointment.id)

        self.assertIn("[!] Could not offer the freed slot", output.getvalue())
        self.assertIn("Outbox failed", output.getvalue())
        self.assertEqual(cancelled.status, Appointment.CANCELLED)
        self.assertEqual(
            self.repo.get("appointments", appointment.id)["status"], Appointment.CANCELLED
        )
        self.assertEqual(len(self.repo.get_all("waiting_list")), 1)

    def test_deleting_a_patient_or_mhwp_removes_their_entry(self):
        self.booking("patient2").join_waiting_list()
        self.booking("patient4").join_waiting_list()
        admin = AdminService(self.repo, self.login("admin"))
        admin.delete_user(self.login("patient2").user.id)
        self.assertEqual(len(self.repo.get_all("waiting_list")), 1)
        admin.delete_user(self.login("mhwp2").user.id)
        self.assertEqual(self.repo.get_all("waiting_list"), [])

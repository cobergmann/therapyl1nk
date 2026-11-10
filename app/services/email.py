"""Email notifications, P-f and the emails of M-b (P6).

With a config.json (see config.example.json) emails go out through
smtplib.SMTP_SSL. Without one, or if sending fails for any reason, the email is
written to data/outbox/ instead, so the program works offline and never crashes.

Note: this module is app.services.email, but "import email.message" inside it
still gets Python's standard library package (imports are absolute).
"""

from pathlib import Path
from typing import List

from app.models.appointment import Appointment
from app.utils.constants import EmailStatus


class EmailService:
    """Does not inherit BaseService: sending an email is not a user's write."""

    def __init__(self, repo, config_path: Path, outbox_dir: Path):
        self.repo = repo
        self.config_path = Path(config_path)
        self.outbox_dir = Path(outbox_dir)

    def send(self, to: str, subject: str, body: str) -> str:
        """Send one email and return EmailStatus.SENT or EmailStatus.OUTBOX. NEVER raises.
        With config.json -> _send_smtp(); on any exception, or with no config ->
        _write_outbox(). Always appends an email_log record:
        {"timestamp", "to", "subject", "status", "error"}."""
        raise NotImplementedError("P6: EmailService.send (P-f)")

    def notify_appointment(self, appt: Appointment, event: str) -> List[str]:
        """P-f / M-b: tell the patient and the MHWP that the appointment was
        confirmed or cancelled (event is Event.CONFIRMED or Event.CANCELLED).
        Looks both users up itself; the caller passes neither.
        Returns [patient_status, mhwp_status], patient first."""
        # MOCK - remove by the end of week 2 (P6). It lets P4 finish confirm/cancel
        # before email exists. It sends nothing and logs nothing.
        return [EmailStatus.OUTBOX, EmailStatus.OUTBOX]

    def _send_smtp(self, to: str, subject: str, body: str) -> None:
        """Send through smtplib.SMTP_SSL using the settings in config.json."""
        raise NotImplementedError("P6: EmailService._send_smtp")

    def _write_outbox(self, to: str, subject: str, body: str) -> Path:
        """Write outbox/<YYYY-MM-DD_HHMM>_<recipient>.txt (create the folder if needed)
        and return its path."""
        raise NotImplementedError("P6: EmailService._write_outbox")

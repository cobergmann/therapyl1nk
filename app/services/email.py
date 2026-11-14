from __future__ import annotations

from pathlib import Path

from app.models.appointment import Appointment
from app.models.user import MHWP, Patient
from app.storage.repository import Repository


class EmailService:
    """Send appointment emails with an outbox fallback."""

    def __init__(
        self, repo: Repository, config_path: Path, outbox_dir: Path
    ) -> None:
        """Store the repository and email configuration paths."""
        raise NotImplementedError

    def send(self, to: str, subject: str, body: str) -> str:
        """Return "sent" or "outbox" and append an email log entry."""
        raise NotImplementedError

    def notify_appointment(
        self,
        appt: Appointment,
        event: str,
        patient: Patient,
        mhwp: MHWP,
    ) -> list[str]:
        """Notify both parties about a confirmed, cancelled or rescheduled appointment."""
        raise NotImplementedError

    def _send_smtp(self, to: str, subject: str, body: str) -> None:
        raise NotImplementedError

    def _write_outbox(self, to: str, subject: str, body: str) -> Path:
        raise NotImplementedError

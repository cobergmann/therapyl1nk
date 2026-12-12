from __future__ import annotations

import json
import smtplib
import ssl
from email.message import EmailMessage
from json import JSONDecodeError
from pathlib import Path
from uuid import uuid4

from app.models.appointment import Appointment
from app.models.user import MHWP, Patient, User
from app.storage.repository import Repository
from app.utils.dates import now_str
from app.utils.errors import DataFileError, ValidationError
from app.utils.validators import validate_email


class EmailService:
    """Send appointment emails with an outbox fallback."""

    def __init__(
        self, repo: Repository, config_path: Path, outbox_dir: Path
    ) -> None:
        """Store the repository and email configuration paths."""
        self.repo = repo
        self.config_path = Path(config_path)
        self.outbox_dir = Path(outbox_dir)

    def send(self, to: str, subject: str, body: str, *, actor: User | None = None) -> str:
        """Return "sent" or "outbox" and append an email log entry."""
        recipient = validate_email(to)
        config = self._load_config()
        status = "outbox"
        detail = "SMTP is not configured."
        outbox_file = None

        if config is not None:
            try:
                self._send_smtp(recipient, subject, body, config)
            except (OSError, smtplib.SMTPException) as error:
                detail = f"SMTP delivery failed: {error}"
            else:
                status = "sent"
                detail = "Email sent through SMTP."

        if status == "outbox":
            outbox_file = self._write_outbox(recipient, subject, body)

        self.repo.add(
            "email_log",
            {
                "to": recipient,
                "subject": subject,
                "status": status,
                "created_at": now_str(),
                "detail": detail,
                "outbox_file": outbox_file.name if outbox_file else None,
            },
            actor=actor,
        )
        return status

    def notify_appointment(
        self,
        appt: Appointment,
        event: str,
        patient: Patient,
        mhwp: MHWP,
        previous_start: str | None = None,
        *,
        actor: User | None = None,
    ) -> list[str]:
        """Notify the MHWP of a request, or both parties of a booking change."""
        event_text = {
            "requested": "requested",
            "confirmed": "confirmed",
            "cancelled": "cancelled",
            "rescheduled": "rescheduled",
        }.get(event)
        if event_text is None:
            raise ValidationError("Unsupported appointment email event.")

        current_start = appt.start.replace("T", " ")
        recipients = (patient.email, mhwp.email)
        if event == "requested":
            recipients = (mhwp.email,)
            body = (
                f"{patient.full_name()} requested an appointment on {current_start}.\n"
                "Sign in to TherapyLink to review the request."
            )
        elif event == "cancelled":
            cancelled_by = next(
                (
                    user.full_name()
                    for user in (patient, mhwp)
                    if user.id is not None and user.id == appt.cancelled_by
                ),
                "Unknown",
            )
            body = (
                f"The appointment between {patient.full_name()} and {mhwp.full_name()} "
                f"on {current_start} has been cancelled.\n"
                f"Cancelled by: {cancelled_by}."
            )
        elif event == "rescheduled":
            if previous_start is None:
                raise ValidationError(
                    "A rescheduled appointment needs its previous time."
                )
            body = (
                "Your TherapyLink appointment has been rescheduled.\n"
                f"Previous time: {previous_start.replace('T', ' ')}\n"
                f"New time: {current_start}\n"
            )
        else:
            body = (
                f"Your TherapyLink appointment on {current_start} "
                f"has been {event_text}.\n"
            )
        body += "\nThis is an automated appointment notification."
        subject = f"TherapyLink appointment {event_text}"

        return [self.send(recipient, subject, body, actor=actor) for recipient in recipients]

    def _send_smtp(
        self, to: str, subject: str, body: str, config: dict[str, object]
    ) -> None:
        message = EmailMessage()
        message["From"] = str(config["from_email"])
        message["To"] = to
        message["Subject"] = subject
        message.set_content(body)

        with smtplib.SMTP(
            str(config["host"]), int(config["port"]), timeout=15
        ) as smtp:
            smtp.ehlo()
            smtp.starttls(context=ssl.create_default_context())
            smtp.ehlo()
            smtp.login(str(config["username"]), str(config["password"]))
            smtp.send_message(message)

    def _write_outbox(self, to: str, subject: str, body: str) -> Path:
        message = EmailMessage()
        message["To"] = to
        message["Subject"] = subject
        message["X-TherapyLink-Status"] = "Outbox: SMTP delivery was unavailable"
        message.set_content(body)

        try:
            self.outbox_dir.mkdir(parents=True, exist_ok=True)
            path = self.outbox_dir / f"email-{uuid4().hex}.eml"
            path.write_bytes(message.as_bytes())
        except OSError as error:
            raise DataFileError(
                "Could not write an appointment email to the outbox."
            ) from error
        return path

    def _load_config(self) -> dict[str, object] | None:
        try:
            with self.config_path.open(encoding="utf-8") as file:
                config = json.load(file)
        except FileNotFoundError:
            return None
        except (OSError, JSONDecodeError) as error:
            raise DataFileError(
                f"Could not read email settings from {self.config_path.name}."
            ) from error

        if type(config) is not dict:
            raise DataFileError("Email settings must be a JSON object.")

        text_fields = ("host", "username", "password", "from_email")
        values = {field: config.get(field) for field in text_fields}
        if any(type(value) is not str for value in values.values()):
            raise DataFileError("Email settings must use text values.")
        if all(not value.strip() for value in values.values()):
            return None
        if any(not value.strip() for value in values.values()):
            raise DataFileError(
                "Email settings are incomplete; check config.example.json."
            )
        config.update({field: value.strip() for field, value in values.items()})

        port = config.get("port")
        if type(port) is not int or not 1 <= port <= 65535:
            raise DataFileError("The SMTP port in config.json is invalid.")
        try:
            config["from_email"] = validate_email(config["from_email"])
        except ValidationError as error:
            raise DataFileError(
                "The sender address in config.json is invalid."
            ) from error
        return config

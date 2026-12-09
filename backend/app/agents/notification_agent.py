"""Agent 6: Notification Agent for privacy-safe in-app & optional SMTP alerts."""

from email.message import EmailMessage
import smtplib
from typing import Optional

from app.config import Settings, get_settings
from app.models import NotificationResponse
from app.services.database_service import DatabaseService, get_database_service


class NotificationAgent:
    """Dispatches non-sensitive workflow notifications to lost & found reporters."""

    AGENT_NAME = "Notification Agent"
    ROLE = "Privacy-Safe Multi-Party Alerts"

    def __init__(
        self,
        db_service: Optional[DatabaseService] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        self._db = db_service or get_database_service()
        self._settings = settings or get_settings()

    def _send_optional_email(
        self,
        recipient_email: Optional[str],
        subject: str,
        body: str,
    ) -> bool:
        """Send an email notification only when SMTP credentials are configured."""
        if not self._settings.email_configured or not recipient_email:
            return False
        try:
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = self._settings.smtp_from_email
            msg["To"] = recipient_email
            msg.set_content(body)

            with smtplib.SMTP(self._settings.smtp_host, self._settings.smtp_port, timeout=5) as server:
                if self._settings.smtp_use_tls:
                    server.starttls()
                if self._settings.smtp_user and self._settings.smtp_password:
                    server.login(self._settings.smtp_user, self._settings.smtp_password)
                server.send_message(msg)
            return True
        except Exception:
            # Do not fail workflow if external SMTP server is unreachable
            return False

    def notify(
        self,
        title: str,
        message: str,
        item_id: Optional[str] = None,
        match_id: Optional[str] = None,
        user_id: Optional[str] = None,
        recipient_email: Optional[str] = None,
        notification_type: str = "workflow_update",
        dedupe: bool = False,
    ) -> NotificationResponse:
        """Persist a privacy-safe in-app notification and optionally send email."""
        notif = self._db.create_notification(
            title=title,
            message=message,
            item_id=item_id,
            match_id=match_id,
            user_id=user_id,
            notification_type=notification_type,
            dedupe_by_match_and_type=dedupe,
        )
        self._send_optional_email(recipient_email, title, message)
        return notif


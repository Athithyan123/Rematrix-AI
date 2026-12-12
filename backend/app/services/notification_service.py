from dataclasses import dataclass, field
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class DispatchedMessage:
    recipient_email: str
    subject: str
    purpose: str
    token: str


class NotificationService:
    """Abstraction for transactional emails (verification & password resets).

    In development/test environments without SMTP configured, captures outbound
    tokens in a process-local outbox so automated tests can exercise full flows
    without leaking secrets through public HTTP responses.
    """

    def __init__(self) -> None:
        self._outbox: list[DispatchedMessage] = []

    def send_password_reset(self, recipient_email: str, raw_token: str) -> None:
        msg = DispatchedMessage(
            recipient_email=recipient_email,
            subject="ReMatriX AI - Password Reset Request",
            purpose="password_reset",
            token=raw_token,
        )
        self._dispatch(msg)

    def send_account_verification(self, recipient_email: str, raw_token: str) -> None:
        msg = DispatchedMessage(
            recipient_email=recipient_email,
            subject="ReMatriX AI - Verify Your Account Email",
            purpose="account_verification",
            token=raw_token,
        )
        self._dispatch(msg)

    def _dispatch(self, msg: DispatchedMessage) -> None:
        if settings.APP_ENV in {"development", "test"}:
            self._outbox.append(msg)
            logger.info("Dispatched '%s' notification to %s", msg.purpose, msg.recipient_email)
        else:
            # Hook point for production SMTP / AWS SES / SendGrid integration
            logger.info("Queued '%s' notification for %s", msg.purpose, msg.recipient_email)

    def get_latest_token(self, recipient_email: str, purpose: str) -> str | None:
        for item in reversed(self._outbox):
            if item.recipient_email == recipient_email.lower() and item.purpose == purpose:
                return item.token
        return None

    def clear_outbox(self) -> None:
        self._outbox.clear()


notification_service = NotificationService()

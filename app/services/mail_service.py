from flask import current_app
from flask_mail import Message
from app.extensions import mail
from config import Config


def send_optional_email(subject: str, recipients: list[str], body_text: str, body_html: str | None = None) -> tuple[bool, str]:
    """Send an email if Flask-Mail is configured; otherwise return (False, reason)."""
    if not Config.is_mail_configured(current_app):
        return False, "Email delivery is not configured in this environment."
    try:
        msg = Message(
            subject=subject,
            recipients=recipients,
            body=body_text,
            html=body_html,
            sender=current_app.config.get("MAIL_DEFAULT_SENDER"),
        )
        mail.send(msg)
        return True, "Sent"
    except Exception as exc:
        current_app.logger.warning("Email send failed: %s", exc)
        return False, f"Email send failed: {exc}"

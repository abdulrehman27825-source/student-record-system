from email.message import EmailMessage
import logging
import smtplib

import httpx

from backend.app.config import get_settings

logger = logging.getLogger(__name__)


async def send_password_reset_email(to_email: str, full_name: str, reset_url: str) -> None:
    """Send password reset email via Resend, SMTP, or console fallback in dev/test."""
    settings = get_settings()
    subject = "Reset your SRMS password"
    html_body = (
        f"<p>Hello {full_name},</p>"
        "<p>You requested a password reset for the Student Record Management System (SRMS).</p>"
        f'<p><a href="{reset_url}">Click here to reset your password</a></p>'
        "<p>This link is single-use and expires in 30 minutes. "
        "If you did not request this, you can safely ignore this email.</p>"
    )
    text_body = (
        f"Hello {full_name},\n\n"
        f"Reset your SRMS password using this link (expires in 30 minutes):\n{reset_url}\n"
    )

    if settings.email_provider == "resend" and settings.resend_api_key:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {settings.resend_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": settings.email_from,
                    "to": [to_email],
                    "subject": subject,
                    "html": html_body,
                    "text": text_body,
                },
            )
            response.raise_for_status()
        return

    if settings.email_provider == "smtp" and settings.smtp_host:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = settings.email_from
        msg["To"] = to_email
        msg.set_content(text_body)
        msg.add_alternative(html_body, subtype="html")
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
            server.starttls()
            if settings.smtp_user and settings.smtp_password:
                server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)
        return

    logger.info("[SRMS DEV EMAIL] Password reset for %s: %s", to_email, reset_url)

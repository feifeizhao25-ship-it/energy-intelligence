"""Notification service: email (SMTP) and SMS.

Email is sent with the standard library (smtplib) using the SMTP settings
from app.config. No SMS provider is configured, so send_sms raises a clear
error instead of silently pretending the message was sent.
"""

import asyncio
import smtplib
from email.message import EmailMessage
from typing import Any, Dict, Optional

from app.config import settings


class NotificationError(RuntimeError):
    """Raised when a notification cannot be sent."""


def _email_content(template: str, template_vars: Dict[str, Any]):
    """Return (subject, plain-text body) for a template."""
    reset_url = template_vars.get("reset_url")
    code = template_vars.get("code")
    link = template_vars.get("link")
    if template == "password_reset" and reset_url:
        subject = "[EnergyIQ] Reset your password"
        body = (
            "Hello,\n\n"
            "We received a request to reset your EnergyIQ password.\n\n"
            "Reset your password using this link:\n"
            + str(reset_url)
            + "\n\n"
            "This link expires in 1 hour. If you did not request a password "
            "reset, you can safely ignore this email.\n\n"
            "EnergyIQ"
        )
        return subject, body
    if code:
        expire = template_vars.get("expire", "15")
        subject = "[EnergyIQ] Your verification code"
        body = (
            "Hello,\n\n"
            "Your EnergyIQ verification code is:\n\n"
            + str(code)
            + "\n\n"
            "This code expires in " + str(expire) + " minutes. "
            "If you did not request this code, you can safely ignore this email.\n\n"
            "EnergyIQ"
        )
        return subject, body
    if link:
        subject = "[EnergyIQ] Sign in to EnergyIQ"
        body = (
            "Hello,\n\n"
            "Use this link to sign in to EnergyIQ:\n"
            + str(link)
            + "\n\n"
            "If you did not request this link, you can safely ignore this email.\n\n"
            "EnergyIQ"
        )
        return subject, body
    subject = "[EnergyIQ] " + str(template)
    body = "\n".join(str(k) + ": " + str(v) for k, v in template_vars.items())
    return subject, body


def _send_email_sync(to: str, subject: str, body: str) -> None:
    msg = EmailMessage()
    msg["From"] = settings.SMTP_FROM
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    port = int(settings.SMTP_PORT)
    host = str(settings.SMTP_HOST)
    if port in (465, 2465):
        server = smtplib.SMTP_SSL(host, port, timeout=30)
    else:
        server = smtplib.SMTP(host, port, timeout=30)
        if port == 587:
            server.starttls()
    try:
        server.login(str(settings.SMTP_USER), str(settings.SMTP_PASS))
        server.send_message(msg)
    finally:
        server.quit()


async def send_email(
    to: str, template: str, template_vars: Optional[Dict[str, Any]] = None
) -> None:
    """Send an email. Raises NotificationError when SMTP is not configured."""
    if (
        not settings.SMTP_HOST
        or not settings.SMTP_USER
        or not settings.SMTP_PASS
        or not settings.SMTP_FROM
    ):
        raise NotificationError("SMTP is not configured")
    subject, body = _email_content(template, template_vars or {})
    await asyncio.to_thread(_send_email_sync, to, subject, body)


async def send_sms(
    phone: str, template: str, template_vars: Optional[Dict[str, Any]] = None
) -> None:
    """Send an SMS. No SMS provider is configured, so this always raises."""
    raise NotificationError("SMS is not configured")


class _NotificationService:
    """Object-style access used by app.api.v1.auth."""

    async def send_email(self, to: str, template: str, template_vars: Optional[Dict[str, Any]] = None) -> None:
        await send_email(to=to, template=template, template_vars=template_vars)

    async def send_sms(self, phone: str, template: str, template_vars: Optional[Dict[str, Any]] = None) -> None:
        await send_sms(phone=phone, template=template, template_vars=template_vars)


notification_service = _NotificationService()

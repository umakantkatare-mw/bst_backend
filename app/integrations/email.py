"""Send email with Resend."""

import asyncio
import os

import resend

from app.core.db import Base  # noqa: F401  (importing db loads the .env file)


class EmailError(Exception):
    """The email could not be sent."""


def _send(to: str, subject: str, text: str, html: str | None) -> None:
    api_key = os.getenv("RESEND_API_KEY")
    sender = os.getenv("RESEND_FROM")
    if not api_key or not sender:
        raise EmailError("RESEND_API_KEY and RESEND_FROM must be set in .env")

    resend.api_key = api_key
    try:
        message = {"from": sender, "to": to, "subject": subject, "text": text}
        if html:
            message["html"] = html
        resend.Emails.send(message)
    except Exception as exc:
        raise EmailError(str(exc)) from exc


async def send_email(to: str, subject: str, text: str, html: str | None = None) -> None:
    """Send an email. Escape any user input that goes into html."""
    # The Resend client blocks, so run it in a thread
    await asyncio.to_thread(_send, to, subject, text, html)

"""Send and verify email OTPs."""

import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
from html import escape

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import SECRET_KEY
from app.integrations.email import send_email
from app.modules.auth.models import EmailOtp

OTP_MINUTES = int(os.getenv("OTP_MINUTES", "10"))
MAX_ATTEMPTS = 5
RESEND_SECONDS = 60


def _hash(email: str, otp: str) -> str:
    # Keyed with the secret, so a leaked table cannot be used to work out the OTPs
    return hmac.new(SECRET_KEY.encode(), f"{email}:{otp}".encode(), hashlib.sha256).hexdigest()


async def send_email_otp(db: AsyncSession, email: str, name: str) -> None:
    """Email a new OTP, which replaces any earlier one. The caller commits.

    Does nothing if one was sent less than RESEND_SECONDS ago.
    Raises EmailError if the email cannot be sent.
    """
    now = datetime.now(timezone.utc)
    record = await db.get(EmailOtp, email, with_for_update=True)
    if record and now - record.sent_at < timedelta(seconds=RESEND_SECONDS):
        return

    otp = f"{secrets.randbelow(1_000_000):06d}"
    if record is None:
        record = EmailOtp(email=email)
        db.add(record)
    record.otp_hash = _hash(email, otp)
    record.attempts = 0
    record.sent_at = now
    record.expires_at = now + timedelta(minutes=OTP_MINUTES)

    await send_email(email, f"{otp} is your BST verification code", *_otp_message(name, otp))


def _otp_message(name: str, otp: str) -> tuple[str, str]:
    """Return the plain text and HTML versions of the OTP email."""
    text = (
        f"Hello {name},\n\n"
        f"Thank you for signing up with BST. Your verification code is:\n\n"
        f"    {otp}\n\n"
        f"It expires in {OTP_MINUTES} minutes. Do not share it with anyone.\n\n"
        f"If you did not request this code, you can ignore this email.\n\n"
        f"Regards,\nBST Team\n"
    )
    html = f"""\
<div style="font-family:Arial,sans-serif;max-width:480px;margin:auto;padding:24px;color:#222">
  <h2 style="margin-top:0">Verify your email</h2>
  <p>Hello {escape(name)},</p>
  <p>Thank you for signing up with BST. Enter this code to verify your email:</p>
  <p style="font-size:32px;font-weight:bold;letter-spacing:8px;text-align:center;
            background:#f3f4f6;padding:16px;border-radius:8px">{otp}</p>
  <p>It expires in <b>{OTP_MINUTES} minutes</b>. Do not share it with anyone.</p>
  <p style="font-size:12px;color:#777">If you did not request this code, you can ignore this email.</p>
  <p>Regards,<br>BST Team</p>
</div>
"""
    return text, html


async def verify_email_otp(db: AsyncSession, email: str, otp: str) -> bool:
    """Check an OTP. A correct one works once. The caller commits on success."""
    record = await db.get(EmailOtp, email, with_for_update=True)
    if (
        record is None
        or record.expires_at < datetime.now(timezone.utc)
        or record.attempts >= MAX_ATTEMPTS
    ):
        return False

    if not hmac.compare_digest(record.otp_hash, _hash(email, otp)):
        record.attempts += 1
        await db.commit()  # saved now, so wrong guesses are always counted
        return False

    await db.delete(record)
    return True

from datetime import datetime

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class EmailOtp(Base):
    """The latest OTP sent to an email address."""

    __tablename__ = "email_otps"
    email: Mapped[str] = mapped_column(String(100), primary_key=True)
    otp_hash: Mapped[str] = mapped_column(String(64), nullable=False)  # never the OTP itself
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

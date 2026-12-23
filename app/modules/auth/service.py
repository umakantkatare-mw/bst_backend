import hmac
import logging
import uuid
from datetime import datetime, timezone

import jwt
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.helpers.email_otp import send_email_otp, verify_email_otp
from app.integrations.email import EmailError
from app.modules.auth import errors
from app.modules.auth.schemas import (
    ChangePassword,
    RefreshRequest,
    SendOtpRequest,
    SigninRequest,
    SignupRequest,
    TokenResponse,
    VerifyOtpRequest,
)
from app.modules.users import db_quries
from app.modules.users.models import ApprovalStatus, User, UserStatus

logger = logging.getLogger(__name__)

# Checked when there is no password to compare, so response time reveals nothing
_DUMMY_HASH = hash_password("not-a-real-password")


def _issue_tokens(user: User) -> TokenResponse:
    """Create a token pair and remember the refresh token. The caller commits."""
    refresh_token = create_refresh_token(user.id, user.password)
    user.refresh_token = hash_token(refresh_token)
    return TokenResponse(
        access_token=create_access_token(user.id, user.password),
        refresh_token=refresh_token,
    )


async def signup(db: AsyncSession, data: SignupRequest) -> User:
    if await db_quries.is_taken(db, data.email, data.phone_number):
        raise errors.already_registered()

    user = User(**data.model_dump())
    # Email before saving: if sending fails, the user can simply sign up again.
    # It also comes before next_member_id, so no one waits on a slow email
    await _send_otp(db, user)

    try:
        user.member_id = await db_quries.next_member_id(db)
        db.add(user)
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        # 23505 is a duplicate value. Anything else is a different problem, so let it be logged
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise errors.already_registered()
        raise
    await db.refresh(user)
    return user


async def _send_otp(db: AsyncSession, user: User) -> None:
    try:
        await send_email_otp(db, user.email, user.name)
    except EmailError:
        logger.exception("Could not send the OTP email")
        await db.rollback()
        raise errors.email_failed()


async def send_otp(db: AsyncSession, data: SendOtpRequest) -> None:
    """Send a new OTP. Says nothing about whether the email is registered."""
    user = await db_quries.get_by_email(db, data.email)
    if user and not user.email_verification:
        await _send_otp(db, user)
        await db.commit()


async def verify_email(db: AsyncSession, data: VerifyOtpRequest) -> None:
    user = await db_quries.get_by_email(db, data.email)
    if user is None or not await verify_email_otp(db, data.email, data.otp):
        raise errors.invalid_otp()

    user.email_verification = True
    user.email_verified_at = datetime.now(timezone.utc)
    await db.commit()


async def signin(db: AsyncSession, data: SigninRequest) -> TokenResponse:
    user = await db_quries.get_by_email(db, data.email)
    stored = user.password if user and user.password else _DUMMY_HASH
    matches = verify_password(data.password, stored)

    if (
        not matches
        or user is None
        or user.password is None
        or user.approval_status != ApprovalStatus.APPROVED
        or user.user_status != UserStatus.ACTIVE
    ):
        raise errors.invalid_credentials()

    # Signing in with the emailed password proves the user owns the address
    if not user.email_verification:
        user.email_verification = True
        user.email_verified_at = datetime.now(timezone.utc)

    tokens = _issue_tokens(user)
    await db.commit()
    return tokens


async def change_password(db: AsyncSession, user: User, data: ChangePassword) -> TokenResponse:
    if not verify_password(data.current_password, user.password):
        raise errors.wrong_current_password()
    if data.new_password == data.current_password:
        raise errors.same_password()

    user.password = hash_password(data.new_password)
    tokens = _issue_tokens(user)
    await db.commit()
    return tokens


async def refresh(db: AsyncSession, data: RefreshRequest) -> TokenResponse:
    """Swap a refresh token for a new pair. Each refresh token works once."""
    try:
        payload = decode_token(data.refresh_token, "refresh")
        user_id = uuid.UUID(payload["sub"])
    except (jwt.InvalidTokenError, ValueError):
        raise errors.invalid_token()

    # Lock the row so the same token cannot be used twice at once
    user = await db_quries.get_by_id(db, user_id, lock=True)
    if (
        user is None
        or user.password is None
        or user.refresh_token is None
        or not hmac.compare_digest(user.refresh_token, hash_token(data.refresh_token))
        or payload["pwd"] != user.password[-16:]
        or user.approval_status != ApprovalStatus.APPROVED
        or user.user_status != UserStatus.ACTIVE
    ):
        raise errors.invalid_token()

    tokens = _issue_tokens(user)
    await db.commit()
    return tokens


async def signout(db: AsyncSession, user: User) -> None:
    user.refresh_token = None
    await db.commit()

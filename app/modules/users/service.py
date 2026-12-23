import logging
import uuid
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.email import EmailError, send_email
from app.core.security import generate_temporary_password, hash_password
from app.modules.users import db_quries, errors
from app.modules.users.models import ApprovalStatus, User, UserStatus

logger = logging.getLogger(__name__)


async def approve(db: AsyncSession, user_id: uuid.UUID) -> User:
    """Approve a request and email a temporary password."""
    user = await db_quries.get_by_id(db, user_id, lock=True)
    if user is None:
        raise errors.user_not_found()
    if user.approval_status == ApprovalStatus.APPROVED:
        raise errors.cannot_approve()

    temporary = generate_temporary_password()
    user.password = hash_password(temporary)
    user.refresh_token = None
    user.approval_status = ApprovalStatus.APPROVED
    user.user_status = UserStatus.ACTIVE

    # Email before saving: if sending fails, the request stays as it was
    try:
        await send_email(
            user.email,
            "Your account has been approved",
            f"Hello {user.name},\n\n"
            f"Your signup request was approved.\n"
            f"Temporary password: {temporary}\n\n"
            f"Sign in and change it to your own password.\n",
        )
    except EmailError:
        logger.exception("Could not send the approval email")
        await db.rollback()
        raise errors.email_failed()

    await db.commit()
    await db.refresh(user)
    return user


async def reject(db: AsyncSession, user_id: uuid.UUID) -> User:
    user = await db_quries.get_by_id(db, user_id, lock=True)
    if user is None:
        raise errors.user_not_found()
    if user.approval_status != ApprovalStatus.PENDING:
        raise errors.not_pending()

    user.approval_status = ApprovalStatus.REJECTED
    await db.commit()
    await db.refresh(user)
    return user

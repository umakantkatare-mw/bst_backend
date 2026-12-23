import uuid

from sqlalchemy import func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import ApprovalStatus, User


async def next_member_id(db: AsyncSession) -> int:
    """The last member_id plus one, so failed signups leave no gaps.

    Other signups wait until this transaction ends, so commit right after.
    """
    await db.execute(text("SELECT pg_advisory_xact_lock(hashtext('users.member_id'))"))
    return await db.scalar(select(func.coalesce(func.max(User.member_id), 0) + 1))


async def get_by_id(db: AsyncSession, user_id: uuid.UUID, lock: bool = False) -> User | None:
    query = select(User).where(User.id == user_id, User.deleted_at.is_(None))
    if lock:
        # Stops two admins approving or rejecting the same user at once
        query = query.with_for_update()
    return await db.scalar(query)


async def get_by_email(db: AsyncSession, email: str) -> User | None:
    return await db.scalar(select(User).where(User.email == email, User.deleted_at.is_(None)))


async def is_taken(db: AsyncSession, email: str, phone_number: str) -> bool:
    # Includes soft-deleted users, because email and phone_number are unique
    query = select(User.id).where(or_(User.email == email, User.phone_number == phone_number)).limit(1)
    return await db.scalar(query) is not None


async def list_pending(db: AsyncSession) -> list[User]:
    query = (
        select(User)
        .where(User.approval_status == ApprovalStatus.PENDING, User.deleted_at.is_(None))
        .order_by(User.created_at)
    )
    return list(await db.scalars(query))

import uuid

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import decode_token
from app.modules.auth import errors
from app.modules.users import db_quries
from app.modules.users.models import User, UserRole, UserStatus

bearer = HTTPBearer(auto_error=False)


async def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> User:
    """The signed-in user."""
    if credentials is None:
        raise errors.invalid_token()
    try:
        payload = decode_token(credentials.credentials, "access")
        user_id = uuid.UUID(payload["sub"])
    except (jwt.InvalidTokenError, ValueError):
        raise errors.invalid_token()

    user = await db_quries.get_by_id(db, user_id)
    if (
        user is None
        or user.password is None
        or user.user_status != UserStatus.ACTIVE
        or payload["pwd"] != user.password[-16:]
    ):
        raise errors.invalid_token()
    return user


async def admin_user(user: User = Depends(current_user)) -> User:
    if user.user_role != UserRole.ADMIN:
        raise errors.admin_only()
    return user

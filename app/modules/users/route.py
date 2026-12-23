import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.modules.users import db_quries, service
from app.modules.auth.dependencies import admin_user, current_user
from app.modules.users.models import User
from app.modules.users.schemas import UserResponse

router = APIRouter()
admin = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(admin_user)])


@router.get("/users/me", response_model=UserResponse, tags=["Users"])
async def me(user: User = Depends(current_user)):
    return user


@admin.get("/signup-requests", response_model=list[UserResponse])
async def signup_requests(db: AsyncSession = Depends(get_db)):
    return await db_quries.list_pending(db)


@admin.post("/users/{user_id}/approve", response_model=UserResponse)
async def approve(user_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    return await service.approve(db, user_id)


@admin.post("/users/{user_id}/reject", response_model=UserResponse)
async def reject(user_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    return await service.reject(db, user_id)


router.include_router(admin)

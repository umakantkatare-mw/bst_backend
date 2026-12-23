from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.modules.auth import service
from app.modules.auth.dependencies import current_user
from app.modules.auth.schemas import (
    ChangePassword,
    RefreshRequest,
    SendOtpRequest,
    SigninRequest,
    SignupRequest,
    TokenResponse,
    VerifyOtpRequest,
)
from app.modules.users.models import User
from app.modules.users.schemas import UserResponse

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def signup(data: SignupRequest, db: AsyncSession = Depends(get_db)):
    return await service.signup(db, data)


@router.post("/signin", response_model=TokenResponse)
async def signin(data: SigninRequest, db: AsyncSession = Depends(get_db)):
    return await service.signin(db, data)


@router.post("/change-password", response_model=TokenResponse)
async def change_password(
    data: ChangePassword,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
):
    return await service.change_password(db, user, data)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(data: RefreshRequest, db: AsyncSession = Depends(get_db)):
    return await service.refresh(db, data)


@router.post("/signout", status_code=status.HTTP_204_NO_CONTENT)
async def signout(
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
):
    await service.signout(db, user)


@router.post("/send-otp")
async def send_otp(data: SendOtpRequest, db: AsyncSession = Depends(get_db)):
    await service.send_otp(db, data)
    return {"status": "success", "message": "If this email needs verification, an OTP has been sent. Check your inbox and spam folder"}


@router.post("/verify-email")
async def verify_email(data: VerifyOtpRequest, db: AsyncSession = Depends(get_db)):
    await service.verify_email(db, data)
    return {"status": "success", "message": "Email verified successfully. Your request is now waiting for admin approval"}

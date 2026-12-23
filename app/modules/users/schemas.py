import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.modules.users.models import ApprovalStatus, UserRole, UserStatus

# Digits with an optional leading "+", 15 characters at most
PHONE_PATTERN = r"^(\+[0-9]{7,14}|[0-9]{7,15})$"


class RequestModel(BaseModel):
    """Base for request bodies: trims spaces and rejects unknown fields."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class UserBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr = Field(..., max_length=100)
    phone_number: str = Field(..., pattern=PHONE_PATTERN)


# Responses

class UserResponse(UserBase):
    """User data sent to clients. Never includes password or refresh_token."""

    model_config = ConfigDict(from_attributes=True)

    # Plain str, so an already stored value cannot fail response validation
    email: str
    phone_number: str
    name: str

    id: uuid.UUID
    member_id: int
    user_role: UserRole
    user_status: UserStatus
    approval_status: ApprovalStatus
    email_verification: bool
    email_verified_at: datetime | None
    created_at: datetime
    updated_at: datetime

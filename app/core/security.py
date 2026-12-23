"""Password hashing, temporary passwords and access tokens."""

import hashlib
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError

from app.core.db import Base  # noqa: F401  (importing db loads the .env file)

# JWT settings, read from .env
SECRET_KEY = os.getenv("SECRET_KEY", "")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "30"))

REFRESH_TOKEN_DAYS = int(os.getenv("REFRESH_TOKEN_DAYS", "7"))

if len(SECRET_KEY) < 32:
    raise RuntimeError("SECRET_KEY must be set in .env (at least 32 characters).")
# Only shared-secret algorithms work with SECRET_KEY
if ALGORITHM not in ("HS256", "HS384", "HS512"):
    raise RuntimeError("JWT_ALGORITHM must be HS256, HS384 or HS512.")
if ACCESS_TOKEN_MINUTES <= 0:
    raise RuntimeError("ACCESS_TOKEN_MINUTES must be greater than 0.")
if REFRESH_TOKEN_DAYS <= 0:
    raise RuntimeError("REFRESH_TOKEN_DAYS must be greater than 0.")

_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    try:
        return _hasher.verify(hashed, password)
    except (Argon2Error, InvalidHashError):
        return False


def generate_temporary_password() -> str:
    return secrets.token_urlsafe(12)


def _create_token(user_id: uuid.UUID, password_hash: str, kind: str, lifetime: timedelta) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": kind,
        # Changing the password changes this value, so older tokens stop working
        "pwd": password_hash[-16:],
        # Makes every token unique, even two created in the same second
        "jti": uuid.uuid4().hex,
        "iat": now,
        "exp": now + lifetime,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def create_access_token(user_id: uuid.UUID, password_hash: str) -> str:
    return _create_token(user_id, password_hash, "access", timedelta(minutes=ACCESS_TOKEN_MINUTES))


def create_refresh_token(user_id: uuid.UUID, password_hash: str) -> str:
    return _create_token(user_id, password_hash, "refresh", timedelta(days=REFRESH_TOKEN_DAYS))


def decode_token(token: str, kind: str) -> dict:
    """Raise jwt.InvalidTokenError if the token is invalid, expired or the wrong kind."""
    payload = jwt.decode(
        token, SECRET_KEY, algorithms=[ALGORITHM], options={"require": ["sub", "exp", "pwd", "type"]}
    )
    if payload["type"] != kind:
        raise jwt.InvalidTokenError("Wrong token type")
    return payload


def hash_token(token: str) -> str:
    """Refresh tokens are stored hashed, so a database leak does not expose them."""
    return hashlib.sha256(token.encode()).hexdigest()

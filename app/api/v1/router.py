"""All version 1 routes, assembled in one place."""

from fastapi import APIRouter

from app.modules.auth.route import router as auth_router
from app.modules.users.route import router as users_router

api_router = APIRouter(prefix="/api/v1")

# Register every module's router here
api_router.include_router(auth_router)
api_router.include_router(users_router)

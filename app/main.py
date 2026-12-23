import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.core.db import check_connection, close_db
from app.core.errors_handlers import register_error_handlers


# Application startup and shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):

    # Startup logic
    print("Application is starting...")
    await check_connection()
    print("Database connected")

    yield

    # Shutdown logic
    print("Application is shutting down...")
    await close_db()


# Initialize FastAPI application
app = FastAPI(
    title="Welcome to BST",
    description="This is a BST Management API built with FastAPI",
    version="1.0.0",
    # lifespan=lifespan
)


# Exception handlers
register_error_handlers(app)


# CORS Middleware
# APP_URL (or APPURL) holds the allowed origin(s), comma-separated.
# The .env file is loaded when app.core.db is imported.
allowed_origins = [
    url.strip().rstrip("/")
    for url in (os.getenv("APP_URL") or os.getenv("APPURL", "")).split(",")
    if url.strip()
]

if not allowed_origins:
    raise RuntimeError("APP_URL is not set. Add it to the .env file.")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Root endpoint
@app.get("/")
async def root():

    return {
        "status": "success",
        "message": "Welcome to BST"
    }


# Health check endpoint
@app.get("/health")
async def health_check():

    return {
        "status": "healthy",
        "message": "API is running successfully"
    }


# Application information
@app.get("/api/info")
async def application_info():

    return {
        "application": "User Management API",
        "version": "1.0.0",
        "framework": "FastAPI"
    }


# class User(BaseModel):
#     name: str 
#     email: str
#     number: str
#     password: str
#     email_verified: bool
#     user_status: str


    
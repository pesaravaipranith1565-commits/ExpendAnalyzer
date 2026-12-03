"""Authentication router: register, login, and current user."""

import time
from collections import defaultdict, deque
from threading import Lock
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.config import settings
from app.schemas.user import TokenResponse, UserLogin, UserRegister, UserResponse
from app.security.dependencies import get_current_user
from app.security.jwt_handler import JWTError, create_access_token
from app.services.auth_service import (
    AuthDatabaseError,
    DuplicateEmailError,
    authenticate_user,
    create_user,
    to_user_response,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

# Simple in-memory sliding-window rate limiter for local development
_LOGIN_WINDOW_SECONDS = 60
_LOGIN_MAX_ATTEMPTS = 10
_login_attempts: dict[str, deque[float]] = defaultdict(deque)
_rate_limit_lock = Lock()


def _enforce_login_rate_limit(client_ip: str) -> None:
    now = time.monotonic()
    with _rate_limit_lock:
        attempts = _login_attempts[client_ip]
        while attempts and now - attempts[0] > _LOGIN_WINDOW_SECONDS:
            attempts.popleft()
        if len(attempts) >= _LOGIN_MAX_ATTEMPTS:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many login attempts. Please try again later.",
            )
        attempts.append(now)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(payload: UserRegister) -> UserResponse:
    """Register a new user account."""
    try:
        user_doc = create_user(payload)
    except DuplicateEmailError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from exc
    except AuthDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service unavailable.",
        ) from exc

    return to_user_response(user_doc)


@router.post("/login", response_model=TokenResponse)
def login_user(payload: UserLogin, request: Request) -> TokenResponse:
    """Authenticate user credentials and return a signed JWT access token."""
    client_ip = request.client.host if request.client else "unknown"
    _enforce_login_rate_limit(client_ip)

    try:
        user_doc = authenticate_user(str(payload.email), payload.password)
    except AuthDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service unavailable.",
        ) from exc

    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        token = create_access_token(user_doc["_id"])
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication service unavailable.",
        ) from exc

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.get("/me", response_model=UserResponse)
def read_current_user(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> UserResponse:
    """Return the authenticated user's profile."""
    return to_user_response(current_user)


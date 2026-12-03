"""JWT access token creation and verification using PyJWT."""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import jwt
from jwt import InvalidTokenError

from app.config import settings


class JWTError(Exception):
    """Generic JWT authentication error."""


def _get_jwt_secret() -> str:
    if not settings.JWT_SECRET_KEY:
        raise JWTError("JWT signing secret is not configured.")
    secret = settings.JWT_SECRET_KEY.get_secret_value().strip()
    if not secret:
        raise JWTError("JWT signing secret is empty.")
    return secret


def create_access_token(
    user_id: str,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a signed JWT access token with UTC timestamps and a unique jti."""
    now = datetime.now(timezone.utc)
    expire = now + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload: dict[str, Any] = {
        "sub": user_id,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(
        payload,
        _get_jwt_secret(),
        algorithm=settings.JWT_ALGORITHM,
    )


def verify_access_token(token: str) -> dict[str, Any]:
    """Verify a JWT access token and return its decoded payload."""
    if not token or not isinstance(token, str):
        raise JWTError("Invalid authentication credentials.")

    try:
        payload = jwt.decode(
            token,
            _get_jwt_secret(),
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["sub", "iat", "exp", "jti"]},
        )
    except InvalidTokenError as exc:
        raise JWTError("Invalid authentication credentials.") from exc

    if not payload.get("sub"):
        raise JWTError("Invalid authentication credentials.")

    return payload


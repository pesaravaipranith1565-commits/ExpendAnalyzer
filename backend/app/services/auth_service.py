"""Authentication service and Cloudant user storage."""

import hashlib
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from ibm_cloud_sdk_core import ApiException
from ibmcloudant.cloudant_v1 import CloudantV1

from app.config import settings
from app.database import CloudantConfigurationError, get_cloudant_client
from app.schemas.user import UserRegister, UserResponse, normalize_email
from app.security.password import hash_password, verify_password


class DuplicateEmailError(Exception):
    """Raised when attempting to register an already-used email."""


class AuthDatabaseError(Exception):
    """Raised when a Cloudant operation fails."""


def _email_index_id(normalized_email: str) -> str:
    digest = hashlib.sha256(normalized_email.encode("utf-8")).hexdigest()
    return f"email_index:{digest}"


def _resolve_client(client: Optional[CloudantV1] = None) -> CloudantV1:
    if client is not None:
        return client
    try:
        return get_cloudant_client(settings)
    except Exception as exc:
        raise AuthDatabaseError("Database service unavailable.") from exc


def to_user_response(user_doc: dict[str, Any]) -> UserResponse:
    """Convert a Cloudant user document to a safe public UserResponse."""
    return UserResponse(
        id=user_doc["_id"],
        name=user_doc["name"],
        email=user_doc["email"],
        is_active=bool(user_doc.get("is_active", True)),
        created_at=user_doc["created_at"],
    )


def create_user(
    payload: UserRegister,
    client: Optional[CloudantV1] = None,
) -> dict[str, Any]:
    """Create a new user in Cloudant with atomic email uniqueness."""
    db_client = _resolve_client(client)
    db_name = settings.IBM_CLOUDANT_DB

    normalized_email = normalize_email(str(payload.email))
    user_id = f"user:{uuid.uuid4()}"
    created_at = datetime.now(timezone.utc).isoformat()
    index_id = _email_index_id(normalized_email)

    email_index_doc = {
        "_id": index_id,
        "type": "email_index",
        "user_id": user_id,
        "created_at": created_at,
    }

    # Atomic create-only reservation for normalized email uniqueness
    try:
        db_client.post_document(db=db_name, document=email_index_doc).get_result()
    except ApiException as exc:
        if exc.code == 409:
            raise DuplicateEmailError("Email is already registered.") from exc
        raise AuthDatabaseError("Database service unavailable.") from exc
    except Exception as exc:
        raise AuthDatabaseError("Database service unavailable.") from exc

    user_doc = {
        "_id": user_id,
        "type": "user",
        "name": payload.name,
        "email": normalized_email,
        "password_hash": hash_password(payload.password),
        "is_active": True,
        "created_at": created_at,
    }

    try:
        db_client.post_document(db=db_name, document=user_doc).get_result()
    except Exception as exc:
        # Best-effort rollback of the email index reservation
        try:
            idx = db_client.get_document(db=db_name, doc_id=index_id).get_result()
            if idx.get("_rev"):
                db_client.delete_document(
                    db=db_name, doc_id=index_id, rev=idx["_rev"]
                ).get_result()
        except Exception:
            pass
        raise AuthDatabaseError("Database service unavailable.") from exc

    return user_doc


def get_user_by_id(
    user_id: str,
    client: Optional[CloudantV1] = None,
) -> Optional[dict[str, Any]]:
    """Retrieve a user document by its _id."""
    if not user_id or not user_id.startswith("user:"):
        return None

    db_client = _resolve_client(client)
    db_name = settings.IBM_CLOUDANT_DB

    try:
        doc = db_client.get_document(db=db_name, doc_id=user_id).get_result()
    except ApiException as exc:
        if exc.code == 404:
            return None
        raise AuthDatabaseError("Database service unavailable.") from exc
    except Exception as exc:
        raise AuthDatabaseError("Database service unavailable.") from exc

    if doc.get("type") != "user":
        return None
    return doc


def get_user_by_email(
    email: str,
    client: Optional[CloudantV1] = None,
) -> Optional[dict[str, Any]]:
    """Retrieve a user document by normalized email via the email index."""
    db_client = _resolve_client(client)
    db_name = settings.IBM_CLOUDANT_DB
    index_id = _email_index_id(normalize_email(email))

    try:
        index_doc = db_client.get_document(db=db_name, doc_id=index_id).get_result()
    except ApiException as exc:
        if exc.code == 404:
            return None
        raise AuthDatabaseError("Database service unavailable.") from exc
    except Exception as exc:
        raise AuthDatabaseError("Database service unavailable.") from exc

    user_id = index_doc.get("user_id")
    if not user_id:
        return None
    return get_user_by_id(user_id, client=db_client)


def authenticate_user(
    email: str,
    password: str,
    client: Optional[CloudantV1] = None,
) -> Optional[dict[str, Any]]:
    """Authenticate a user by email and password."""
    user_doc = get_user_by_email(email, client=client)
    if not user_doc:
        return None
    if not user_doc.get("is_active", False):
        return None
    if not verify_password(password, user_doc.get("password_hash", "")):
        return None
    return user_doc

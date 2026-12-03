"""Cloudant repository for user-owned categories and monthly budgets."""

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from ibm_cloud_sdk_core import ApiException
from ibmcloudant.cloudant_v1 import CloudantV1

from app.config import settings
from app.database import get_cloudant_client


class CategoryBudgetDatabaseError(Exception):
    """Raised when a Cloudant category/budget operation fails."""


def _resolve_client(client: Optional[CloudantV1] = None) -> CloudantV1:
    if client is not None:
        return client
    try:
        return get_cloudant_client(settings)
    except Exception as exc:
        raise CategoryBudgetDatabaseError("Database service unavailable.") from exc


def create_category(
    user_id: str,
    name: str,
    transaction_type: str,
    color: str,
    client: Optional[CloudantV1] = None,
) -> dict[str, Any]:
    db_client = _resolve_client(client)
    now = datetime.now(timezone.utc).isoformat()
    doc = {
        "_id": f"category:{uuid.uuid4()}",
        "type": "category",
        "user_id": user_id,
        "name": name,
        "transaction_type": transaction_type,
        "color": color,
        "is_archived": False,
        "created_at": now,
        "updated_at": now,
    }
    try:
        res = db_client.post_document(db=settings.IBM_CLOUDANT_DB, document=doc).get_result()
        doc["_rev"] = res.get("rev")
        return doc
    except Exception as exc:
        raise CategoryBudgetDatabaseError("Database service unavailable.") from exc


def list_custom_categories(
    user_id: str,
    client: Optional[CloudantV1] = None,
) -> list[dict[str, Any]]:
    db_client = _resolve_client(client)
    try:
        res = db_client.post_find(
            db=settings.IBM_CLOUDANT_DB,
            selector={"type": "category", "user_id": user_id},
            limit=100,
        ).get_result()
        return res.get("docs", [])
    except Exception as exc:
        raise CategoryBudgetDatabaseError("Database service unavailable.") from exc


def update_category(
    user_id: str,
    category_id: str,
    updates: dict[str, Any],
    client: Optional[CloudantV1] = None,
) -> Optional[dict[str, Any]]:
    db_client = _resolve_client(client)
    try:
        existing = db_client.get_document(db=settings.IBM_CLOUDANT_DB, doc_id=category_id).get_result()
    except ApiException as exc:
        if exc.code == 404:
            return None
        raise CategoryBudgetDatabaseError("Database service unavailable.") from exc
    except Exception as exc:
        raise CategoryBudgetDatabaseError("Database service unavailable.") from exc

    if existing.get("type") != "category" or existing.get("user_id") != user_id:
        return None

    updated = {
        **existing,
        **updates,
        "_id": existing["_id"],
        "_rev": existing["_rev"],
        "user_id": existing["user_id"],
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        res = db_client.put_document(
            db=settings.IBM_CLOUDANT_DB, doc_id=category_id, document=updated
        ).get_result()
        updated["_rev"] = res.get("rev", updated["_rev"])
        return updated
    except Exception as exc:
        raise CategoryBudgetDatabaseError("Database service unavailable.") from exc


def upsert_budget(
    user_id: str,
    month: str,
    category: str,
    limit_minor: int,
    client: Optional[CloudantV1] = None,
) -> dict[str, Any]:
    db_client = _resolve_client(client)
    doc_id = f"budget:{user_id}:{month}:{category}"
    now = datetime.now(timezone.utc).isoformat()
    try:
        existing = db_client.get_document(db=settings.IBM_CLOUDANT_DB, doc_id=doc_id).get_result()
        doc = {
            **existing,
            "limit_minor": limit_minor,
            "updated_at": now,
        }
        res = db_client.put_document(
            db=settings.IBM_CLOUDANT_DB, doc_id=doc_id, document=doc
        ).get_result()
        doc["_rev"] = res.get("rev", doc.get("_rev"))
        return doc
    except ApiException as exc:
        if exc.code != 404:
            raise CategoryBudgetDatabaseError("Database service unavailable.") from exc
    except Exception as exc:
        raise CategoryBudgetDatabaseError("Database service unavailable.") from exc

    doc = {
        "_id": doc_id,
        "type": "budget",
        "user_id": user_id,
        "month": month,
        "category": category,
        "limit_minor": limit_minor,
        "created_at": now,
        "updated_at": now,
    }
    try:
        res = db_client.post_document(db=settings.IBM_CLOUDANT_DB, document=doc).get_result()
        doc["_rev"] = res.get("rev")
        return doc
    except Exception as exc:
        raise CategoryBudgetDatabaseError("Database service unavailable.") from exc


def list_budgets(
    user_id: str,
    month: Optional[str] = None,
    client: Optional[CloudantV1] = None,
) -> list[dict[str, Any]]:
    db_client = _resolve_client(client)
    selector: dict[str, Any] = {"type": "budget", "user_id": user_id}
    if month:
        selector["month"] = month
    try:
        res = db_client.post_find(
            db=settings.IBM_CLOUDANT_DB,
            selector=selector,
            limit=100,
        ).get_result()
        return res.get("docs", [])
    except Exception as exc:
        raise CategoryBudgetDatabaseError("Database service unavailable.") from exc


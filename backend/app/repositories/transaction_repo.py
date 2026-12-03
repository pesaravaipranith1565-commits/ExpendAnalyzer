"""Cloudant repository for user-owned income and expense transactions."""

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from ibm_cloud_sdk_core import ApiException
from ibmcloudant.cloudant_v1 import CloudantV1

from app.config import settings
from app.database import get_cloudant_client

TRANSACTION_INDEX_DDOC = "transactions_by_user_date_ddoc"
TRANSACTION_INDEX_NAME = "transactions_by_user_date_idx"


class TransactionNotFoundError(Exception):
    """Raised when a transaction is missing or not owned by the user."""


class TransactionConflictError(Exception):
    """Raised on Cloudant document revision conflict (HTTP 409)."""


class TransactionDatabaseError(Exception):
    """Raised when a Cloudant operation fails."""


def _resolve_client(client: Optional[CloudantV1] = None) -> CloudantV1:
    if client is not None:
        return client
    try:
        return get_cloudant_client(settings)
    except Exception as exc:
        raise TransactionDatabaseError("Database service unavailable.") from exc


def ensure_transaction_index(client: Optional[CloudantV1] = None) -> None:
    """Create the Mango JSON index for user-scoped transaction queries."""
    db_client = _resolve_client(client)
    try:
        db_client.post_index(
            db=settings.IBM_CLOUDANT_DB,
            ddoc=TRANSACTION_INDEX_DDOC,
            name=TRANSACTION_INDEX_NAME,
            index={"fields": ["type", "user_id", "date", "_id"]},
            type="json",
        ).get_result()
    except Exception as exc:
        raise TransactionDatabaseError("Database service unavailable.") from exc


def create_transaction(
    user_id: str,
    data: dict[str, Any],
    client: Optional[CloudantV1] = None,
) -> dict[str, Any]:
    """Persist a new transaction document owned by user_id."""
    db_client = _resolve_client(client)
    now = datetime.now(timezone.utc).isoformat()
    doc = {
        "_id": f"transaction:{uuid.uuid4()}",
        "type": "transaction",
        "user_id": user_id,
        "transaction_type": data["transaction_type"],
        "title": data["title"],
        "amount_minor": data["amount_minor"],
        "currency": data["currency"],
        "category": data["category"],
        "description": data["description"],
        "date": data["date"],
        "created_at": now,
        "updated_at": now,
    }

    try:
        res = db_client.post_document(
            db=settings.IBM_CLOUDANT_DB,
            document=doc,
        ).get_result()
        doc["_rev"] = res.get("rev")
        return doc
    except ApiException as exc:
        if exc.code == 409:
            raise TransactionConflictError("Transaction conflict.") from exc
        raise TransactionDatabaseError("Database service unavailable.") from exc
    except Exception as exc:
        raise TransactionDatabaseError("Database service unavailable.") from exc


def get_transaction_by_id(
    user_id: str,
    transaction_id: str,
    client: Optional[CloudantV1] = None,
) -> Optional[dict[str, Any]]:
    """Retrieve a transaction by ID, enforcing ownership."""
    if not transaction_id or not transaction_id.startswith("transaction:"):
        return None

    db_client = _resolve_client(client)
    try:
        doc = db_client.get_document(
            db=settings.IBM_CLOUDANT_DB,
            doc_id=transaction_id,
        ).get_result()
    except ApiException as exc:
        if exc.code == 404:
            return None
        raise TransactionDatabaseError("Database service unavailable.") from exc
    except Exception as exc:
        raise TransactionDatabaseError("Database service unavailable.") from exc

    if doc.get("type") != "transaction" or doc.get("user_id") != user_id:
        return None
    return doc


def _build_selector(
    user_id: str,
    transaction_type: Optional[str] = None,
    category: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> dict[str, Any]:
    selector: dict[str, Any] = {
        "type": "transaction",
        "user_id": user_id,
    }
    if transaction_type:
        selector["transaction_type"] = transaction_type
    if category:
        selector["category"] = category
    if start_date or end_date:
        date_filter: dict[str, str] = {}
        if start_date:
            date_filter["$gte"] = start_date
        if end_date:
            date_filter["$lte"] = end_date
        selector["date"] = date_filter
    return selector


def list_transactions(
    user_id: str,
    transaction_type: Optional[str] = None,
    category: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = 20,
    bookmark: Optional[str] = None,
    client: Optional[CloudantV1] = None,
) -> tuple[list[dict[str, Any]], Optional[str]]:
    """List user-owned transactions using an indexed Mango query."""
    db_client = _resolve_client(client)
    selector = _build_selector(
        user_id=user_id,
        transaction_type=transaction_type,
        category=category,
        start_date=start_date,
        end_date=end_date,
    )

    kwargs: dict[str, Any] = {
        "db": settings.IBM_CLOUDANT_DB,
        "selector": selector,
        "sort": [{"date": "desc"}, {"_id": "desc"}],
        "limit": limit,
        "use_index": [TRANSACTION_INDEX_DDOC, TRANSACTION_INDEX_NAME],
    }
    if bookmark:
        kwargs["bookmark"] = bookmark

    try:
        res = db_client.post_find(**kwargs).get_result()
    except Exception as exc:
        raise TransactionDatabaseError("Database service unavailable.") from exc

    docs = res.get("docs", [])
    next_bm = res.get("bookmark") if len(docs) == limit else None
    return docs, next_bm


def update_transaction(
    user_id: str,
    transaction_id: str,
    updates: dict[str, Any],
    client: Optional[CloudantV1] = None,
) -> dict[str, Any]:
    """Update a user-owned transaction using its latest Cloudant revision."""
    db_client = _resolve_client(client)
    existing = get_transaction_by_id(user_id, transaction_id, client=db_client)
    if not existing:
        raise TransactionNotFoundError("Transaction not found.")

    updated_doc = {
        **existing,
        **updates,
        "_id": existing["_id"],
        "_rev": existing["_rev"],
        "type": "transaction",
        "user_id": existing["user_id"],
        "created_at": existing["created_at"],
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        res = db_client.put_document(
            db=settings.IBM_CLOUDANT_DB,
            doc_id=transaction_id,
            document=updated_doc,
        ).get_result()
        updated_doc["_rev"] = res.get("rev", updated_doc["_rev"])
        return updated_doc
    except ApiException as exc:
        if exc.code == 409:
            raise TransactionConflictError("Transaction update conflict.") from exc
        if exc.code == 404:
            raise TransactionNotFoundError("Transaction not found.") from exc
        raise TransactionDatabaseError("Database service unavailable.") from exc
    except Exception as exc:
        raise TransactionDatabaseError("Database service unavailable.") from exc


def delete_transaction(
    user_id: str,
    transaction_id: str,
    client: Optional[CloudantV1] = None,
) -> None:
    """Delete a user-owned transaction using its latest Cloudant revision."""
    db_client = _resolve_client(client)
    existing = get_transaction_by_id(user_id, transaction_id, client=db_client)
    if not existing:
        raise TransactionNotFoundError("Transaction not found.")

    try:
        db_client.delete_document(
            db=settings.IBM_CLOUDANT_DB,
            doc_id=transaction_id,
            rev=existing["_rev"],
        ).get_result()
    except ApiException as exc:
        if exc.code == 409:
            raise TransactionConflictError("Transaction delete conflict.") from exc
        if exc.code == 404:
            raise TransactionNotFoundError("Transaction not found.") from exc
        raise TransactionDatabaseError("Database service unavailable.") from exc
    except Exception as exc:
        raise TransactionDatabaseError("Database service unavailable.") from exc


def get_transaction_summary(
    user_id: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    client: Optional[CloudantV1] = None,
) -> dict[str, int]:
    """Aggregate exact integer paise totals across all matching user pages."""
    db_client = _resolve_client(client)
    total_income_minor = 0
    total_expenses_minor = 0
    transaction_count = 0
    bookmark: Optional[str] = None
    page_size = 100

    while True:
        docs, next_bm = list_transactions(
            user_id=user_id,
            start_date=start_date,
            end_date=end_date,
            limit=page_size,
            bookmark=bookmark,
            client=db_client,
        )
        for doc in docs:
            amount_minor = int(doc.get("amount_minor", 0))
            if doc.get("transaction_type") == "income":
                total_income_minor += amount_minor
            elif doc.get("transaction_type") == "expense":
                total_expenses_minor += amount_minor
            transaction_count += 1

        if not next_bm or len(docs) < page_size:
            break
        bookmark = next_bm

    return {
        "total_income_minor": total_income_minor,
        "total_expenses_minor": total_expenses_minor,
        "balance_minor": total_income_minor - total_expenses_minor,
        "transaction_count": transaction_count,
    }


"""Business logic for income and expense transactions."""

from datetime import date as dt_date
from typing import Any, Optional

from app.repositories import transaction_repo
from app.schemas.transaction import (
    TransactionCreate,
    TransactionListResponse,
    TransactionResponse,
    TransactionSummaryResponse,
    TransactionUpdate,
    paise_to_rupees_str,
    parse_rupees_to_paise,
    validate_category_for_type,
)


def to_transaction_response(doc: dict[str, Any]) -> TransactionResponse:
    """Convert a Cloudant transaction document to a public TransactionResponse."""
    return TransactionResponse(
        id=doc["_id"],
        transaction_type=doc["transaction_type"],
        title=doc["title"],
        amount=paise_to_rupees_str(int(doc["amount_minor"])),
        currency=doc["currency"],
        category=doc["category"],
        description=doc.get("description", ""),
        date=dt_date.fromisoformat(doc["date"]),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


def add_transaction(user_id: str, payload: TransactionCreate) -> TransactionResponse:
    """Create a new income or expense transaction."""
    data = {
        "transaction_type": payload.transaction_type,
        "title": payload.title,
        "amount_minor": parse_rupees_to_paise(payload.amount),
        "currency": payload.currency,
        "category": payload.category,
        "description": payload.description,
        "date": payload.date.isoformat(),
    }
    doc = transaction_repo.create_transaction(user_id=user_id, data=data)
    return to_transaction_response(doc)


def get_transaction(user_id: str, transaction_id: str) -> TransactionResponse:
    """Retrieve a single transaction owned by the user."""
    doc = transaction_repo.get_transaction_by_id(
        user_id=user_id,
        transaction_id=transaction_id,
    )
    if not doc:
        raise transaction_repo.TransactionNotFoundError("Transaction not found.")
    return to_transaction_response(doc)


def list_user_transactions(
    user_id: str,
    transaction_type: Optional[str] = None,
    category: Optional[str] = None,
    start_date: Optional[dt_date] = None,
    end_date: Optional[dt_date] = None,
    limit: int = 20,
    bookmark: Optional[str] = None,
) -> TransactionListResponse:
    """List paginated transactions for the authenticated user."""
    docs, next_bm = transaction_repo.list_transactions(
        user_id=user_id,
        transaction_type=transaction_type,
        category=category,
        start_date=start_date.isoformat() if start_date else None,
        end_date=end_date.isoformat() if end_date else None,
        limit=limit,
        bookmark=bookmark,
    )
    return TransactionListResponse(
        items=[to_transaction_response(doc) for doc in docs],
        next_bookmark=next_bm,
        limit=limit,
    )


def update_user_transaction(
    user_id: str,
    transaction_id: str,
    payload: TransactionUpdate,
) -> TransactionResponse:
    """Update a user-owned transaction, revalidating category vs. type."""
    existing = transaction_repo.get_transaction_by_id(
        user_id=user_id,
        transaction_id=transaction_id,
    )
    if not existing:
        raise transaction_repo.TransactionNotFoundError("Transaction not found.")

    effective_type = payload.transaction_type or existing["transaction_type"]
    effective_category = payload.category or existing["category"]
    validate_category_for_type(effective_type, effective_category)

    updates: dict[str, Any] = {}
    if payload.transaction_type is not None:
        updates["transaction_type"] = payload.transaction_type
    if payload.title is not None:
        updates["title"] = payload.title
    if payload.amount is not None:
        updates["amount_minor"] = parse_rupees_to_paise(payload.amount)
    if payload.currency is not None:
        updates["currency"] = payload.currency
    if payload.category is not None:
        updates["category"] = payload.category
    if payload.description is not None:
        updates["description"] = payload.description
    if payload.date is not None:
        updates["date"] = payload.date.isoformat()

    updated_doc = transaction_repo.update_transaction(
        user_id=user_id,
        transaction_id=transaction_id,
        updates=updates,
    )
    return to_transaction_response(updated_doc)


def delete_user_transaction(user_id: str, transaction_id: str) -> None:
    """Delete a user-owned transaction."""
    transaction_repo.delete_transaction(
        user_id=user_id,
        transaction_id=transaction_id,
    )


def get_user_summary(
    user_id: str,
    start_date: Optional[dt_date] = None,
    end_date: Optional[dt_date] = None,
) -> TransactionSummaryResponse:
    """Compute exact financial summary for the authenticated user."""
    totals = transaction_repo.get_transaction_summary(
        user_id=user_id,
        start_date=start_date.isoformat() if start_date else None,
        end_date=end_date.isoformat() if end_date else None,
    )
    return TransactionSummaryResponse(
        currency="INR",
        total_income=paise_to_rupees_str(totals["total_income_minor"]),
        total_expenses=paise_to_rupees_str(totals["total_expenses_minor"]),
        balance=paise_to_rupees_str(totals["balance_minor"]),
        transaction_count=totals["transaction_count"],
    )


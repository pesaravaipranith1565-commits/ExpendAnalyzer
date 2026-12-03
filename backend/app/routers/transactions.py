"""Authenticated REST endpoints for income and expense transactions."""

from datetime import date as dt_date
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.repositories.transaction_repo import (
    TransactionConflictError,
    TransactionDatabaseError,
    TransactionNotFoundError,
)
from app.schemas.transaction import (
    TransactionCreate,
    TransactionListResponse,
    TransactionResponse,
    TransactionSummaryResponse,
    TransactionType,
    TransactionUpdate,
)
from app.security.dependencies import get_current_user
from app.services import transaction_service

router = APIRouter(prefix="/transactions", tags=["Transactions"])


def _validate_date_range(
    start_date: Optional[dt_date],
    end_date: Optional[dt_date],
) -> None:
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="start_date cannot be after end_date.",
        )


@router.post(
    "",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_transaction(
    payload: TransactionCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> TransactionResponse:
    """Create a new income or expense transaction."""
    try:
        return transaction_service.add_transaction(current_user["_id"], payload)
    except TransactionConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Transaction conflict.",
        ) from exc
    except TransactionDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service unavailable.",
        ) from exc


@router.get("", response_model=TransactionListResponse)
def list_transactions(
    transaction_type: Optional[TransactionType] = Query(default=None),
    category: Optional[str] = Query(default=None),
    start_date: Optional[dt_date] = Query(default=None),
    end_date: Optional[dt_date] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    bookmark: Optional[str] = Query(default=None),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> TransactionListResponse:
    """List paginated transactions for the authenticated user."""
    _validate_date_range(start_date, end_date)
    try:
        return transaction_service.list_user_transactions(
            user_id=current_user["_id"],
            transaction_type=transaction_type,
            category=category,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            bookmark=bookmark,
        )
    except TransactionDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service unavailable.",
        ) from exc


# Static /summary route must be registered before /{transaction_id}
@router.get("/summary", response_model=TransactionSummaryResponse)
def get_summary(
    start_date: Optional[dt_date] = Query(default=None),
    end_date: Optional[dt_date] = Query(default=None),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> TransactionSummaryResponse:
    """Return exact financial summary for the authenticated user."""
    _validate_date_range(start_date, end_date)
    try:
        return transaction_service.get_user_summary(
            user_id=current_user["_id"],
            start_date=start_date,
            end_date=end_date,
        )
    except TransactionDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service unavailable.",
        ) from exc


@router.get("/{transaction_id}", response_model=TransactionResponse)
def get_transaction(
    transaction_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> TransactionResponse:
    """Get a single transaction owned by the authenticated user."""
    try:
        return transaction_service.get_transaction(
            user_id=current_user["_id"],
            transaction_id=transaction_id,
        )
    except TransactionNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found.",
        ) from exc
    except TransactionDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service unavailable.",
        ) from exc


@router.patch("/{transaction_id}", response_model=TransactionResponse)
def update_transaction(
    transaction_id: str,
    payload: TransactionUpdate,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> TransactionResponse:
    """Update a transaction owned by the authenticated user."""
    try:
        return transaction_service.update_user_transaction(
            user_id=current_user["_id"],
            transaction_id=transaction_id,
            payload=payload,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except TransactionNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found.",
        ) from exc
    except TransactionConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Transaction conflict.",
        ) from exc
    except TransactionDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service unavailable.",
        ) from exc


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(
    transaction_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> Response:
    """Delete a transaction owned by the authenticated user."""
    try:
        transaction_service.delete_user_transaction(
            user_id=current_user["_id"],
            transaction_id=transaction_id,
        )
    except TransactionNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found.",
        ) from exc
    except TransactionConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Transaction conflict.",
        ) from exc
    except TransactionDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service unavailable.",
        ) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


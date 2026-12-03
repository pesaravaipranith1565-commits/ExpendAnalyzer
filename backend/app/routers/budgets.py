"""Authenticated endpoints for monthly budgets."""

from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.repositories.category_budget_repo import CategoryBudgetDatabaseError
from app.schemas.category_budget import BudgetResponse, BudgetUpsert
from app.security.dependencies import get_current_user
from app.services import category_budget_service

router = APIRouter(prefix="/budgets", tags=["Budgets"])


@router.get("", response_model=list[BudgetResponse])
def get_budgets(
    month: Optional[str] = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> list[BudgetResponse]:
    try:
        return category_budget_service.list_monthly_budgets(current_user["_id"], month=month)
    except CategoryBudgetDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service unavailable.",
        ) from exc


@router.put("", response_model=BudgetResponse)
def upsert_budget(
    payload: BudgetUpsert,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> BudgetResponse:
    try:
        return category_budget_service.upsert_monthly_budget(current_user["_id"], payload)
    except CategoryBudgetDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service unavailable.",
        ) from exc


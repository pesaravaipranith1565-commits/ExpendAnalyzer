"""Authenticated endpoints for custom categories."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from app.repositories.category_budget_repo import CategoryBudgetDatabaseError
from app.schemas.category_budget import (
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
)
from app.security.dependencies import get_current_user
from app.services import category_budget_service

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.get("", response_model=list[CategoryResponse])
def get_categories(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> list[CategoryResponse]:
    try:
        return category_budget_service.list_all_categories(current_user["_id"])
    except CategoryBudgetDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service unavailable.",
        ) from exc


@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> CategoryResponse:
    try:
        return category_budget_service.create_custom_category(current_user["_id"], payload)
    except CategoryBudgetDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service unavailable.",
        ) from exc


@router.patch("/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: str,
    payload: CategoryUpdate,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> CategoryResponse:
    try:
        updated = category_budget_service.update_custom_category(
            current_user["_id"], category_id, payload
        )
    except CategoryBudgetDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service unavailable.",
        ) from exc
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )
    return updated


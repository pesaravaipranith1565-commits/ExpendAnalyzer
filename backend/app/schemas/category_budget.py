"""Pydantic schemas for custom categories and monthly budgets."""

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.transaction import (
    TransactionType,
    paise_to_rupees_str,
    parse_rupees_to_paise,
)

BudgetStatus = Literal["Normal", "Warning", "Limit Reached", "Exceeded"]


class CategoryCreate(BaseModel):
    """Create a custom income or expense category."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=50)
    transaction_type: TransactionType
    color: str = Field(default="#6366f1", max_length=20)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Category name cannot be empty.")
        return cleaned


class CategoryUpdate(BaseModel):
    """Update or archive a custom category."""

    model_config = ConfigDict(extra="forbid")

    name: Optional[str] = Field(default=None, min_length=1, max_length=50)
    color: Optional[str] = Field(default=None, max_length=20)
    is_archived: Optional[bool] = None


class CategoryResponse(BaseModel):
    """Public category representation."""

    id: str
    name: str
    transaction_type: TransactionType
    color: str
    is_default: bool = False
    is_archived: bool = False


class BudgetUpsert(BaseModel):
    """Create or update a monthly budget (overall or category-specific)."""

    model_config = ConfigDict(extra="forbid")

    month: str = Field(..., pattern=r"^\d{4}-\d{2}$")
    category: str = Field(default="OVERALL", min_length=1, max_length=50)
    limit_amount: str

    @field_validator("limit_amount")
    @classmethod
    def validate_limit(cls, value: str) -> str:
        paise = parse_rupees_to_paise(value)
        return paise_to_rupees_str(paise)


class BudgetResponse(BaseModel):
    """Budget with live utilization and warning status."""

    id: str
    month: str
    category: str
    limit_amount: str
    spent_amount: str
    remaining_amount: str
    utilization_percent: float
    status: BudgetStatus


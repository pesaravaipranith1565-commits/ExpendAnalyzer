"""Pydantic schemas and exact-paise monetary helpers for transactions."""

from datetime import date as dt_date
from decimal import Decimal, InvalidOperation
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

TransactionType = Literal["income", "expense"]

EXPENSE_CATEGORIES: tuple[str, ...] = (
    "Food",
    "Shopping",
    "Transport",
    "Education",
    "Rent",
    "Healthcare",
    "Entertainment",
    "Bills",
    "Subscriptions",
    "Other",
)

INCOME_CATEGORIES: tuple[str, ...] = (
    "Salary",
    "Allowance",
    "Freelance",
    "Business",
    "Gifts",
    "Scholarship",
    "Other",
)

# Maximum single transaction: ₹1,000,000,000.00 (100,000,000,000 paise)
MAX_AMOUNT_MINOR = 100_000_000_000


def parse_rupees_to_paise(raw_amount: object) -> int:
    """Parse a decimal string (or Decimal/int) in INR to integer paise."""
    if isinstance(raw_amount, bool):
        raise ValueError("Amount must be a valid decimal string.")
    text = str(raw_amount).strip()
    if not text:
        raise ValueError("Amount is required.")
    try:
        dec = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError("Amount must be a valid decimal number.") from exc

    if not dec.is_finite():
        raise ValueError("Amount must be a finite number.")
    if dec <= 0:
        raise ValueError("Amount must be greater than zero.")

    exponent = dec.as_tuple().exponent
    if isinstance(exponent, int) and exponent < -2:
        raise ValueError("Amount must have at most two decimal places.")

    paise = int((dec * 100).to_integral_exact())
    if paise <= 0 or paise > MAX_AMOUNT_MINOR:
        raise ValueError("Amount exceeds the allowed range.")
    return paise


def paise_to_rupees_str(amount_minor: int) -> str:
    """Convert integer paise to an exact two-decimal rupee string."""
    sign = "-" if amount_minor < 0 else ""
    abs_val = abs(amount_minor)
    whole, frac = divmod(abs_val, 100)
    return f"{sign}{whole}.{frac:02d}"


def validate_category_for_type(transaction_type: str, category: str) -> str:
    """Ensure category is valid for the given transaction_type."""
    allowed = EXPENSE_CATEGORIES if transaction_type == "expense" else INCOME_CATEGORIES
    if category not in allowed:
        raise ValueError(
            f"Category '{category}' is not valid for {transaction_type}. "
            f"Allowed: {', '.join(allowed)}"
        )
    return category


class TransactionCreate(BaseModel):
    """Request schema for creating an income or expense transaction."""

    model_config = ConfigDict(extra="forbid")

    transaction_type: TransactionType
    title: str = Field(..., min_length=1, max_length=100)
    amount: str
    currency: Literal["INR"] = "INR"
    category: str
    description: str = Field(default="", max_length=500)
    date: dt_date

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned or len(cleaned) > 100:
            raise ValueError("Title must be between 1 and 100 characters.")
        return cleaned

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, value: str) -> str:
        paise = parse_rupees_to_paise(value)
        return paise_to_rupees_str(paise)

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def validate_category_match(self) -> "TransactionCreate":
        validate_category_for_type(self.transaction_type, self.category)
        return self


class TransactionUpdate(BaseModel):
    """Request schema for partially updating a transaction."""

    model_config = ConfigDict(extra="forbid")

    transaction_type: Optional[TransactionType] = None
    title: Optional[str] = Field(default=None, min_length=1, max_length=100)
    amount: Optional[str] = None
    currency: Optional[Literal["INR"]] = None
    category: Optional[str] = None
    description: Optional[str] = Field(default=None, max_length=500)
    date: Optional[dt_date] = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned or len(cleaned) > 100:
            raise ValueError("Title must be between 1 and 100 characters.")
        return cleaned

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        paise = parse_rupees_to_paise(value)
        return paise_to_rupees_str(paise)

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        return value.strip()


class TransactionResponse(BaseModel):
    """Public transaction response model."""

    id: str
    transaction_type: TransactionType
    title: str
    amount: str
    currency: str
    category: str
    description: str
    date: dt_date
    created_at: str
    updated_at: str


class TransactionListResponse(BaseModel):
    """Paginated list of transactions."""

    items: list[TransactionResponse]
    next_bookmark: Optional[str] = None
    limit: int


class TransactionSummaryResponse(BaseModel):
    """Exact financial summary for the authenticated user."""

    currency: str = "INR"
    total_income: str
    total_expenses: str
    balance: str
    transaction_count: int


"""Business logic for categories and monthly budgets."""

from calendar import monthrange
from typing import Optional

from app.repositories import category_budget_repo, transaction_repo
from app.schemas.category_budget import (
    BudgetResponse,
    BudgetStatus,
    BudgetUpsert,
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
)
from app.schemas.transaction import (
    EXPENSE_CATEGORIES,
    INCOME_CATEGORIES,
    paise_to_rupees_str,
    parse_rupees_to_paise,
)


def compute_budget_status(utilization_percent: float) -> BudgetStatus:
    """Classify budget utilization per project thresholds."""
    if utilization_percent < 80.0:
        return "Normal"
    if utilization_percent < 100.0:
        return "Warning"
    if utilization_percent == 100.0:
        return "Limit Reached"
    return "Exceeded"


def list_all_categories(user_id: str) -> list[CategoryResponse]:
    """Return default categories plus user's custom categories."""
    items: list[CategoryResponse] = []
    for name in EXPENSE_CATEGORIES:
        items.append(
            CategoryResponse(
                id=f"default:expense:{name}",
                name=name,
                transaction_type="expense",
                color="#6366f1",
                is_default=True,
                is_archived=False,
            )
        )
    for name in INCOME_CATEGORIES:
        items.append(
            CategoryResponse(
                id=f"default:income:{name}",
                name=name,
                transaction_type="income",
                color="#10b981",
                is_default=True,
                is_archived=False,
            )
        )
    for doc in category_budget_repo.list_custom_categories(user_id):
        items.append(
            CategoryResponse(
                id=doc["_id"],
                name=doc["name"],
                transaction_type=doc["transaction_type"],
                color=doc.get("color", "#6366f1"),
                is_default=False,
                is_archived=bool(doc.get("is_archived", False)),
            )
        )
    return items


def create_custom_category(user_id: str, payload: CategoryCreate) -> CategoryResponse:
    doc = category_budget_repo.create_category(
        user_id=user_id,
        name=payload.name,
        transaction_type=payload.transaction_type,
        color=payload.color,
    )
    return CategoryResponse(
        id=doc["_id"],
        name=doc["name"],
        transaction_type=doc["transaction_type"],
        color=doc["color"],
        is_default=False,
        is_archived=False,
    )


def update_custom_category(
    user_id: str, category_id: str, payload: CategoryUpdate
) -> Optional[CategoryResponse]:
    updates = {k: v for k, v in payload.model_dump().items() if v is not None}
    doc = category_budget_repo.update_category(user_id, category_id, updates)
    if not doc:
        return None
    return CategoryResponse(
        id=doc["_id"],
        name=doc["name"],
        transaction_type=doc["transaction_type"],
        color=doc.get("color", "#6366f1"),
        is_default=False,
        is_archived=bool(doc.get("is_archived", False)),
    )


def _month_bounds(month: str) -> tuple[str, str]:
    year_s, mon_s = month.split("-")
    year, mon = int(year_s), int(mon_s)
    last_day = monthrange(year, mon)[1]
    return f"{year:04d}-{mon:02d}-01", f"{year:04d}-{mon:02d}-{last_day:02d}"


def _spent_by_category_for_month(user_id: str, month: str) -> dict[str, int]:
    start_date, end_date = _month_bounds(month)
    spent: dict[str, int] = {"OVERALL": 0}
    bookmark: Optional[str] = None
    while True:
        docs, next_bm = transaction_repo.list_transactions(
            user_id=user_id,
            transaction_type="expense",
            start_date=start_date,
            end_date=end_date,
            limit=100,
            bookmark=bookmark,
        )
        for doc in docs:
            amt = int(doc.get("amount_minor", 0))
            cat = doc.get("category", "Other")
            spent["OVERALL"] += amt
            spent[cat] = spent.get(cat, 0) + amt
        if not next_bm or len(docs) < 100:
            break
        bookmark = next_bm
    return spent


def upsert_monthly_budget(user_id: str, payload: BudgetUpsert) -> BudgetResponse:
    limit_minor = parse_rupees_to_paise(payload.limit_amount)
    doc = category_budget_repo.upsert_budget(
        user_id=user_id,
        month=payload.month,
        category=payload.category,
        limit_minor=limit_minor,
    )
    spent_map = _spent_by_category_for_month(user_id, payload.month)
    spent_minor = spent_map.get(payload.category, 0)
    util = round((spent_minor / limit_minor) * 100, 2) if limit_minor > 0 else 0.0
    return BudgetResponse(
        id=doc["_id"],
        month=doc["month"],
        category=doc["category"],
        limit_amount=paise_to_rupees_str(limit_minor),
        spent_amount=paise_to_rupees_str(spent_minor),
        remaining_amount=paise_to_rupees_str(limit_minor - spent_minor),
        utilization_percent=util,
        status=compute_budget_status(util),
    )


def list_monthly_budgets(
    user_id: str, month: Optional[str] = None
) -> list[BudgetResponse]:
    docs = category_budget_repo.list_budgets(user_id=user_id, month=month)
    spent_cache: dict[str, dict[str, int]] = {}
    results: list[BudgetResponse] = []
    for doc in docs:
        m = doc["month"]
        if m not in spent_cache:
            spent_cache[m] = _spent_by_category_for_month(user_id, m)
        limit_minor = int(doc["limit_minor"])
        spent_minor = spent_cache[m].get(doc["category"], 0)
        util = round((spent_minor / limit_minor) * 100, 2) if limit_minor > 0 else 0.0
        results.append(
            BudgetResponse(
                id=doc["_id"],
                month=m,
                category=doc["category"],
                limit_amount=paise_to_rupees_str(limit_minor),
                spent_amount=paise_to_rupees_str(spent_minor),
                remaining_amount=paise_to_rupees_str(limit_minor - spent_minor),
                utilization_percent=util,
                status=compute_budget_status(util),
            )
        )
    return results


"""Authenticated ML & predictive analytics endpoints."""

from collections import defaultdict
from typing import Any

from fastapi import APIRouter, Depends, Query

from app.repositories import transaction_repo
from app.schemas.transaction import paise_to_rupees_str, parse_rupees_to_paise
from app.security.dependencies import get_current_user
from app.services import category_budget_service, ml_service

router = APIRouter(prefix="/analytics", tags=["ML & Analytics"])


def _fetch_all_user_docs(user_id: str) -> list[dict[str, Any]]:
    all_docs: list[dict[str, Any]] = []
    bookmark = None
    while True:
        docs, next_bm = transaction_repo.list_transactions(
            user_id=user_id, limit=100, bookmark=bookmark
        )
        all_docs.extend(docs)
        if not next_bm or len(docs) < 100:
            break
        bookmark = next_bm
    return all_docs


@router.get("/overview")
def analytics_overview(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Return anomalies, forecasts, health score, subscriptions, heatmap, and eco score."""
    uid = current_user["_id"]
    docs = _fetch_all_user_docs(uid)
    total_income_minor = sum(
        int(d.get("amount_minor", 0)) for d in docs if d.get("transaction_type") == "income"
    )
    total_expenses_minor = sum(
        int(d.get("amount_minor", 0)) for d in docs if d.get("transaction_type") == "expense"
    )
    balance_minor = total_income_minor - total_expenses_minor
    budgets = category_budget_service.list_monthly_budgets(uid)
    exceeded = sum(1 for b in budgets if b.status in ("Limit Reached", "Exceeded"))

    cat_breakdown: dict[str, int] = defaultdict(int)
    heatmap: dict[str, int] = defaultdict(int)
    for d in docs:
        if d.get("transaction_type") == "expense":
            amt = int(d["amount_minor"])
            cat_breakdown[d["category"]] += amt
            heatmap[d["date"]] += amt

    risk_level = (
        "High"
        if balance_minor < 0
        else "Medium"
        if total_income_minor > 0
        and total_expenses_minor > total_income_minor * 0.8
        else "Low"
    )

    return {
        "health_score": ml_service.compute_health_score(
            total_income_minor, total_expenses_minor, exceeded
        ),
        "anomalies": ml_service.detect_anomalies(docs),
        "forecast": ml_service.forecast_expenses(docs, months=3),
        "subscriptions": ml_service.detect_subscriptions(docs),
        "cashflow_risk": {"level": risk_level, "balance": paise_to_rupees_str(balance_minor)},
        "eco_insights": ml_service.eco_insights(docs),
        "category_breakdown": [
            {"category": k, "amount": float(paise_to_rupees_str(v))}
            for k, v in sorted(cat_breakdown.items(), key=lambda x: x[1], reverse=True)
        ],
        "spending_heatmap": [
            {"date": k, "amount": float(paise_to_rupees_str(v))}
            for k, v in sorted(heatmap.items())
        ],
    }


@router.get("/simulate")
def simulate_what_if(
    extra_monthly_savings: str = Query(default="1000.00"),
    months: int = Query(default=12, ge=1, le=60),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    uid = current_user["_id"]
    summary = transaction_repo.get_transaction_summary(uid)
    extra_minor = parse_rupees_to_paise(extra_monthly_savings)
    return ml_service.what_if_simulation(
        summary["total_income_minor"],
        summary["total_expenses_minor"],
        extra_minor,
        months=months,
    )


@router.get("/optimize-budget")
def optimize_budget_endpoint(
    target_monthly_budget: str = Query(default="15000.00"),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> list[dict[str, Any]]:
    uid = current_user["_id"]
    docs = _fetch_all_user_docs(uid)
    target_minor = parse_rupees_to_paise(target_monthly_budget)
    return ml_service.optimize_budget(docs, target_minor)


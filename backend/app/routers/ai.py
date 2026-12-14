"""Authenticated IBM Granite AI & financial storytelling endpoints."""

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.repositories import transaction_repo
from app.routers.analytics import _fetch_all_user_docs
from app.security.dependencies import get_current_user
from app.services import ai_service

router = APIRouter(prefix="/ai", tags=["AI Assistant"])


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=500)


@router.get("/recommendations")
def get_recommendations(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    uid = current_user["_id"]
    docs = _fetch_all_user_docs(uid)
    summary = transaction_repo.get_transaction_summary(uid)
    return ai_service.generate_recommendations(
        summary["total_income_minor"], summary["total_expenses_minor"], docs
    )


@router.post("/chat")
def ai_chat(
    payload: ChatRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, str]:
    from collections import defaultdict
    from fastapi import HTTPException, status
    from app.schemas.transaction import paise_to_rupees_str
    from app.services import category_budget_service

    uid = current_user["_id"]
    docs = _fetch_all_user_docs(uid)
    total_income_minor = sum(
        int(d.get("amount_minor", 0)) for d in docs if d.get("transaction_type") == "income"
    )
    total_expenses_minor = sum(
        int(d.get("amount_minor", 0)) for d in docs if d.get("transaction_type") == "expense"
    )

    cat_totals: dict[str, int] = defaultdict(int)
    for d in docs:
        if d.get("transaction_type") == "expense":
            cat_totals[d.get("category", "Other")] += int(d.get("amount_minor", 0))
    cat_summary = ", ".join(
        f"{k} INR {paise_to_rupees_str(v)}"
        for k, v in sorted(cat_totals.items(), key=lambda x: x[1], reverse=True)[:5]
    )

    budgets = category_budget_service.list_monthly_budgets(uid)
    budget_summary = ", ".join(
        f"{b.category} ({b.month}): {b.spent_amount}/{b.limit_amount} INR ({b.status})"
        for b in budgets[:5]
    )

    try:
        return ai_service.chat_with_assistant(
            payload.question,
            total_income_minor,
            total_expenses_minor,
            category_summary=cat_summary,
            budget_summary=budget_summary,
        )
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@router.get("/story")
def ai_story(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, str]:
    uid = current_user["_id"]
    summary = transaction_repo.get_transaction_summary(uid)
    return ai_service.generate_financial_story(
        summary["total_income_minor"],
        summary["total_expenses_minor"],
        summary["transaction_count"],
    )


@router.post("/improvement-plan")
def improvement_plan(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Integrated 'Improve My Finances' workflow combining ML, budgets, and AI."""
    from app.services import category_budget_service, ml_service

    uid = current_user["_id"]
    docs = _fetch_all_user_docs(uid)
    summary = transaction_repo.get_transaction_summary(uid)
    budgets = category_budget_service.list_monthly_budgets(uid)
    exceeded = sum(1 for b in budgets if b.status in ("Limit Reached", "Exceeded"))
    health = ml_service.compute_health_score(
        summary["total_income_minor"], summary["total_expenses_minor"], exceeded
    )
    anomalies = ml_service.detect_anomalies(docs)
    forecast = ml_service.forecast_expenses(docs, months=3)
    recs = ai_service.generate_recommendations(
        summary["total_income_minor"], summary["total_expenses_minor"], docs
    )
    return {
        "health_score": health,
        "anomalies_count": len(anomalies),
        "forecast_next_3_months": forecast,
        "recommendations": recs["recommendations"],
        "provider": recs["provider"],
    }


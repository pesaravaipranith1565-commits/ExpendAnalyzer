"""Machine learning and predictive financial analytics using Scikit-learn and NumPy."""

from collections import defaultdict
from typing import Any

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression

from app.schemas.transaction import paise_to_rupees_str


def detect_anomalies(docs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Detect unusual expense transactions using IsolationForest (or z-score for small sets)."""
    expenses = [d for d in docs if d.get("transaction_type") == "expense"]
    if len(expenses) < 3:
        return []

    amounts = np.array([[int(d["amount_minor"])] for d in expenses], dtype=float)
    if len(expenses) >= 5:
        model = IsolationForest(contamination=0.15, random_state=42)
        preds = model.fit_predict(amounts)
        anomalies = [
            {
                "id": expenses[i]["_id"],
                "title": expenses[i]["title"],
                "category": expenses[i]["category"],
                "amount": paise_to_rupees_str(int(expenses[i]["amount_minor"])),
                "date": expenses[i]["date"],
                "reason": "Flagged by IsolationForest as an outlier compared to your usual spending.",
            }
            for i, p in enumerate(preds)
            if p == -1
        ]
        return anomalies

    mean = float(np.mean(amounts))
    std = float(np.std(amounts)) or 1.0
    return [
        {
            "id": d["_id"],
            "title": d["title"],
            "category": d["category"],
            "amount": paise_to_rupees_str(int(d["amount_minor"])),
            "date": d["date"],
            "reason": "Significantly above your average transaction amount.",
        }
        for d in expenses
        if (int(d["amount_minor"]) - mean) / std > 1.5
    ]


def forecast_expenses(docs: list[dict[str, Any]], months: int = 3) -> list[dict[str, Any]]:
    """Forecast future monthly expenses using LinearRegression."""
    monthly: dict[str, int] = defaultdict(int)
    for d in docs:
        if d.get("transaction_type") == "expense":
            month_key = d["date"][:7]
            monthly[month_key] += int(d["amount_minor"])

    if not monthly:
        return [
            {"month_offset": i + 1, "predicted_expenses": "0.00"}
            for i in range(months)
        ]

    sorted_months = sorted(monthly.keys())
    y = np.array([monthly[m] for m in sorted_months], dtype=float)
    if len(y) == 1:
        val = paise_to_rupees_str(int(y[0]))
        return [{"month_offset": i + 1, "predicted_expenses": val} for i in range(months)]

    x = np.arange(len(y)).reshape(-1, 1)
    model = LinearRegression().fit(x, y)
    future_x = np.arange(len(y), len(y) + months).reshape(-1, 1)
    preds = np.maximum(model.predict(future_x), 0)
    return [
        {"month_offset": i + 1, "predicted_expenses": paise_to_rupees_str(int(round(p)))}
        for i, p in enumerate(preds)
    ]


def compute_health_score(
    total_income_minor: int,
    total_expenses_minor: int,
    budget_exceeded_count: int = 0,
) -> dict[str, Any]:
    """Compute a 0-100 financial health score."""
    if total_income_minor <= 0:
        savings_rate = 0.0
        score = 40 if total_expenses_minor == 0 else 25
    else:
        savings_rate = (total_income_minor - total_expenses_minor) / total_income_minor
        score = int(max(0, min(100, 50 + savings_rate * 50 - budget_exceeded_count * 10)))

    label = "Excellent" if score >= 80 else "Good" if score >= 60 else "Fair" if score >= 40 else "Needs Attention"
    return {
        "score": score,
        "label": label,
        "savings_rate_percent": round(savings_rate * 100, 2),
    }


def detect_subscriptions(docs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Detect recurring subscription-like expenses."""
    groups: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    for d in docs:
        if d.get("transaction_type") == "expense":
            key = (d["title"].strip().lower(), int(d["amount_minor"]))
            groups[key].append(d)

    subs = []
    for (title, amt), items in groups.items():
        if len(items) >= 2 or any(i.get("category") == "Subscriptions" for i in items):
            subs.append(
                {
                    "title": items[0]["title"],
                    "amount": paise_to_rupees_str(amt),
                    "occurrences": len(items),
                    "category": items[0]["category"],
                }
            )
    return subs


def what_if_simulation(
    total_income_minor: int,
    total_expenses_minor: int,
    extra_monthly_savings_minor: int,
    months: int = 12,
) -> dict[str, Any]:
    """Simulate future savings and digital twin balance."""
    current_monthly_net = total_income_minor - total_expenses_minor
    projected_monthly_net = current_monthly_net + extra_monthly_savings_minor
    return {
        "months": months,
        "baseline_projected_balance": paise_to_rupees_str(current_monthly_net * months),
        "simulated_projected_balance": paise_to_rupees_str(projected_monthly_net * months),
        "additional_savings_gained": paise_to_rupees_str(extra_monthly_savings_minor * months),
    }


def optimize_budget(docs: list[dict[str, Any]], target_monthly_minor: int) -> list[dict[str, Any]]:
    """Suggest optimized category caps proportional to historical spending."""
    cat_totals: dict[str, int] = defaultdict(int)
    for d in docs:
        if d.get("transaction_type") == "expense":
            cat_totals[d["category"]] += int(d["amount_minor"])

    total_spent = sum(cat_totals.values())
    if total_spent <= 0:
        return []

    return [
        {
            "category": cat,
            "current_spent": paise_to_rupees_str(amt),
            "recommended_cap": paise_to_rupees_str(int(round((amt / total_spent) * target_monthly_minor))),
        }
        for cat, amt in sorted(cat_totals.items(), key=lambda x: x[1], reverse=True)
    ]


def eco_insights(docs: list[dict[str, Any]]) -> dict[str, Any]:
    """Estimate environmental impact based on expense categories."""
    weights = {"Transport": 0.8, "Shopping": 0.7, "Food": 0.5, "Bills": 0.4}
    total_exp = 0
    weighted = 0.0
    for d in docs:
        if d.get("transaction_type") == "expense":
            amt = int(d["amount_minor"])
            total_exp += amt
            weighted += amt * weights.get(d["category"], 0.2)
    eco_score = 100 if total_exp == 0 else max(10, int(100 - (weighted / total_exp) * 60))
    return {
        "eco_score": eco_score,
        "tip": "Prioritize public transport, local produce, and digital receipts to improve your eco score.",
    }


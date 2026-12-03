"""Additional portfolio features: Receipt OCR, Alerts, Goals, Challenges, Exports."""

import csv
import io
import re
import time
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, File, Response, UploadFile

from app.repositories import transaction_repo
from app.routers.analytics import _fetch_all_user_docs
from app.schemas.transaction import (
    EXPENSE_CATEGORIES,
    INCOME_CATEGORIES,
    TransactionCreate,
)
from app.security.dependencies import get_current_user
from app.services import category_budget_service, ocr_service, report_service, transaction_service

router = APIRouter(prefix="/features", tags=["Features & Exports"])


@router.post("/receipt-ocr")
async def scan_receipt(
    file: UploadFile = File(...),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    content = await file.read()
    return ocr_service.extract_receipt_fields(content)


@router.get("/alerts")
def get_alerts(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> list[dict[str, str]]:
    uid = current_user["_id"]
    budgets = category_budget_service.list_monthly_budgets(uid)
    alerts = []
    for b in budgets:
        if b.status in ("Warning", "Limit Reached", "Exceeded"):
            alerts.append(
                {
                    "level": b.status,
                    "message": f"{b.category} budget for {b.month} is at {b.utilization_percent}% ({b.status}).",
                }
            )
    return alerts


@router.get("/challenges")
def get_savings_challenges(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> list[dict[str, Any]]:
    return [
        {"id": "no-spend-weekend", "title": "No-Spend Weekend", "target": "Save INR 500", "reward_points": 50},
        {"id": "coffee-brew", "title": "Home-Brewed Week", "target": "Skip cafe purchases for 7 days", "reward_points": 75},
        {"id": "20-percent-rule", "title": "20% Savings Sprint", "target": "Save 20% of monthly income", "reward_points": 150},
    ]


@router.get("/security-alerts")
def get_security_alerts(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Return security notifications and actionable protection suggestions."""
    from app.services import ml_service

    docs = _fetch_all_user_docs(current_user["_id"])
    anomalies = ml_service.detect_anomalies(docs)
    alerts = []
    if anomalies:
        alerts.append(
            {
                "severity": "warning",
                "message": (
                    f"{len(anomalies)} unusual transaction(s) detected. "
                    "Verify that all recent entries were authorized by you."
                ),
            }
        )
    else:
        alerts.append(
            {
                "severity": "ok",
                "message": "No unauthorized access or suspicious record activity detected.",
            }
        )

    suggestions = [
        "Use a strong, unique passphrase (12+ characters) for your ExpendAnalyzer account.",
        "Always click Sign Out when using a shared or public computer.",
        "Review flagged unusual transactions promptly in Transactions & Budgets.",
        "Never share your exported CSV/PDF reports or JWT session tokens publicly.",
    ]
    return {"alerts": alerts, "suggestions": suggestions}


@router.get("/export/csv")
def export_csv(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> Response:
    docs = _fetch_all_user_docs(current_user["_id"])
    csv_data = report_service.generate_csv_report(docs)
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=expendanalyzer_report.csv"},
    )


@router.get("/export/pdf")
def export_pdf(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> Response:
    uid = current_user["_id"]
    docs = _fetch_all_user_docs(uid)
    summary = transaction_repo.get_transaction_summary(uid)
    pdf_bytes = report_service.generate_pdf_report(
        docs, summary["total_income_minor"], summary["total_expenses_minor"]
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=expendanalyzer_report.pdf"},
    )


def _parse_csv_date(raw_date: str) -> str:
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(raw_date.strip(), fmt).date().isoformat()
        except ValueError:
            continue
    return raw_date.strip()


def _clean_csv_amount(raw_amount: str) -> str:
    cleaned = re.sub(r"[₹,\s]|INR|Rs\.?", "", raw_amount, flags=re.IGNORECASE)
    return cleaned.strip()


def _match_category(tx_type: str, raw_cat: str) -> str:
    allowed = EXPENSE_CATEGORIES if tx_type == "expense" else INCOME_CATEGORIES
    lookup = {c.lower(): c for c in allowed}
    return lookup.get(raw_cat.strip().lower(), "Other")


@router.post("/import/csv")
async def import_csv(
    file: UploadFile = File(...),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Import income and expense transactions from an uploaded CSV report."""
    raw = await file.read()
    text = raw.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))

    valid_docs: list[dict[str, Any]] = []
    skipped = 0
    errors: list[str] = []

    from datetime import timezone
    import uuid
    from ibmcloudant.cloudant_v1 import BulkDocs
    from app.config import settings
    from app.database import get_cloudant_client
    from app.schemas.transaction import parse_rupees_to_paise

    now_iso = datetime.now(timezone.utc).isoformat()

    for idx, row in enumerate(reader, start=2):
        norm = {k.strip().lower(): (v.strip() if v else "") for k, v in row.items() if k}
        tx_type = (norm.get("type") or norm.get("transaction_type") or "expense").lower()
        if tx_type not in ("income", "expense"):
            tx_type = "expense"
        title = norm.get("title") or norm.get("description") or "Imported Transaction"
        category = _match_category(tx_type, norm.get("category") or "Other")
        amount = _clean_csv_amount(norm.get("amount (inr)") or norm.get("amount") or "")
        date_val = _parse_csv_date(norm.get("date") or "")
        desc = norm.get("description") or ""

        try:
            payload = TransactionCreate(
                transaction_type=tx_type,  # type: ignore[arg-type]
                title=title[:100],
                amount=amount,
                currency="INR",
                category=category,
                description=desc[:500],
                date=date_val,  # type: ignore[arg-type]
            )
            valid_docs.append(
                {
                    "_id": f"transaction:{uuid.uuid4()}",
                    "type": "transaction",
                    "user_id": current_user["_id"],
                    "transaction_type": payload.transaction_type,
                    "title": payload.title,
                    "amount_minor": parse_rupees_to_paise(payload.amount),
                    "currency": payload.currency,
                    "category": payload.category,
                    "description": payload.description,
                    "date": payload.date.isoformat(),
                    "created_at": now_iso,
                    "updated_at": now_iso,
                }
            )
        except Exception as exc:
            skipped += 1
            if len(errors) < 5:
                errors.append(f"Row {idx}: {exc}")

    imported = 0
    if valid_docs:
        db_client = get_cloudant_client(settings)
        db_client.post_bulk_docs(
            db=settings.IBM_CLOUDANT_DB,
            bulk_docs=BulkDocs(docs=valid_docs),
        ).get_result()
        imported = len(valid_docs)

    return {"imported_count": imported, "skipped_count": skipped, "errors": errors}


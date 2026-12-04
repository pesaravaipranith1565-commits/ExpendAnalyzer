"""Tests for Categories, Budgets, ML Analytics, AI Assistant, and Exports."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.security.jwt_handler import create_access_token
from tests.test_transactions import FakeTransactionCloudantClient

client = TestClient(app)


@pytest.fixture()
def fake_full_db(monkeypatch: pytest.MonkeyPatch) -> FakeTransactionCloudantClient:
    fake = FakeTransactionCloudantClient()
    fake.docs["user:test"] = {
        "_id": "user:test",
        "_rev": "1-u",
        "type": "user",
        "name": "Test User",
        "email": "test@example.com",
        "is_active": True,
        "created_at": "2026-11-30T00:00:00+00:00",
    }
    monkeypatch.setattr("app.services.auth_service.get_cloudant_client", lambda _cfg: fake)
    monkeypatch.setattr("app.repositories.transaction_repo.get_cloudant_client", lambda _cfg: fake)
    monkeypatch.setattr("app.repositories.category_budget_repo.get_cloudant_client", lambda _cfg: fake)
    return fake


def _hdr() -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token('user:test')}"}


def test_categories_and_budgets_lifecycle(fake_full_db: FakeTransactionCloudantClient) -> None:
    cats = client.get("/categories", headers=_hdr())
    assert cats.status_code == 200
    assert len(cats.json()) >= 17

    created = client.post(
        "/categories",
        headers=_hdr(),
        json={"name": "Gym", "transaction_type": "expense", "color": "#ec4899"},
    )
    assert created.status_code == 201
    cat_id = created.json()["id"]

    archived = client.patch(f"/categories/{cat_id}", headers=_hdr(), json={"is_archived": True})
    assert archived.status_code == 200
    assert archived.json()["is_archived"] is True

    client.post(
        "/transactions",
        headers=_hdr(),
        json={"transaction_type": "expense", "title": "Lunch", "amount": "850.00", "category": "Food", "date": "2026-11-15"},
    )
    budget = client.put(
        "/budgets",
        headers=_hdr(),
        json={"month": "2026-11", "category": "Food", "limit_amount": "1000.00"},
    )
    assert budget.status_code == 200
    assert budget.json()["status"] == "Warning"
    assert budget.json()["utilization_percent"] == 85.0


def test_analytics_ai_and_exports(
    fake_full_db: FakeTransactionCloudantClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.services.ai_service._call_granite",
        lambda _prompt: "Mocked Granite response.",
    )
    client.post(
        "/transactions",
        headers=_hdr(),
        json={"transaction_type": "income", "title": "Salary", "amount": "50000.00", "category": "Salary", "date": "2026-11-01"},
    )
    client.post(
        "/transactions",
        headers=_hdr(),
        json={"transaction_type": "expense", "title": "Rent", "amount": "15000.00", "category": "Rent", "date": "2026-11-02"},
    )

    overview = client.get("/analytics/overview", headers=_hdr())
    assert overview.status_code == 200
    assert "health_score" in overview.json()
    assert "forecast" in overview.json()

    sim = client.get("/analytics/simulate?extra_monthly_savings=2000&months=6", headers=_hdr())
    assert sim.status_code == 200
    assert sim.json()["additional_savings_gained"] == "12000.00"

    recs = client.get("/ai/recommendations", headers=_hdr())
    assert recs.status_code == 200
    assert len(recs.json()["recommendations"]) >= 1

    chat = client.post("/ai/chat", headers=_hdr(), json={"question": "How can I save more?"})
    assert chat.status_code == 200
    assert "answer" in chat.json()

    csv_resp = client.get("/features/export/csv", headers=_hdr())
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]

    pdf_resp = client.get("/features/export/pdf", headers=_hdr())
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"


"""Comprehensive unit and API tests for income and expense transactions."""

from typing import Any
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from ibm_cloud_sdk_core import ApiException

from app.main import app
from app.security.jwt_handler import create_access_token

client = TestClient(app)


class FakeTransactionCloudantClient:
    """In-memory fake Cloudant client supporting Mango find, put, and delete."""

    def __init__(self) -> None:
        self.docs: dict[str, dict[str, Any]] = {}
        self.fail_with_conflict = False
        self.fail_with_error = False

    def post_document(self, db: str, document: dict[str, Any]) -> MagicMock:
        if self.fail_with_error:
            raise RuntimeError("cloudant-down")
        res = MagicMock()
        doc_id = document["_id"]
        if doc_id in self.docs:
            raise ApiException(code=409, message="conflict")
        stored = dict(document)
        stored["_rev"] = "1-abc"
        self.docs[doc_id] = stored
        res.get_result.return_value = {"ok": True, "id": doc_id, "rev": stored["_rev"]}
        return res

    def get_document(self, db: str, doc_id: str) -> MagicMock:
        if self.fail_with_error:
            raise RuntimeError("cloudant-down")
        res = MagicMock()
        if doc_id not in self.docs:
            raise ApiException(code=404, message="not found")
        res.get_result.return_value = dict(self.docs[doc_id])
        return res

    def put_document(self, db: str, doc_id: str, document: dict[str, Any]) -> MagicMock:
        if self.fail_with_error:
            raise RuntimeError("cloudant-down")
        if self.fail_with_conflict:
            raise ApiException(code=409, message="conflict")
        res = MagicMock()
        stored = dict(document)
        stored["_rev"] = "2-def"
        self.docs[doc_id] = stored
        res.get_result.return_value = {"ok": True, "id": doc_id, "rev": stored["_rev"]}
        return res

    def delete_document(self, db: str, doc_id: str, rev: str) -> MagicMock:
        if self.fail_with_error:
            raise RuntimeError("cloudant-down")
        if self.fail_with_conflict:
            raise ApiException(code=409, message="conflict")
        res = MagicMock()
        self.docs.pop(doc_id, None)
        res.get_result.return_value = {"ok": True, "id": doc_id, "rev": "3-del"}
        return res

    def post_find(
        self,
        db: str,
        selector: dict[str, Any],
        sort: list[dict[str, str]] | None = None,
        limit: int = 20,
        bookmark: str | None = None,
        use_index: Any = None,
    ) -> MagicMock:
        if self.fail_with_error:
            raise RuntimeError("cloudant-down")
        matches = []
        for doc in self.docs.values():
            if doc.get("type") != selector.get("type"):
                continue
            if doc.get("user_id") != selector.get("user_id"):
                continue
            if "transaction_type" in selector and doc.get("transaction_type") != selector["transaction_type"]:
                continue
            if "category" in selector and doc.get("category") != selector["category"]:
                continue
            if "date" in selector:
                d = doc.get("date", "")
                if "$gte" in selector["date"] and d < selector["date"]["$gte"]:
                    continue
                if "$lte" in selector["date"] and d > selector["date"]["$lte"]:
                    continue
            matches.append(dict(doc))

        matches.sort(key=lambda x: (x["date"], x["_id"]), reverse=True)
        offset = int(bookmark) if bookmark else 0
        page = matches[offset : offset + limit]
        next_bm = str(offset + limit) if offset + limit < len(matches) else None

        res = MagicMock()
        res.get_result.return_value = {"docs": page, "bookmark": next_bm}
        return res


@pytest.fixture()
def fake_tx_db(monkeypatch: pytest.MonkeyPatch) -> FakeTransactionCloudantClient:
    fake = FakeTransactionCloudantClient()
    fake.docs["user:a"] = {
        "_id": "user:a",
        "_rev": "1-ua",
        "type": "user",
        "name": "User A",
        "email": "a@example.com",
        "is_active": True,
        "created_at": "2026-11-30T00:00:00+00:00",
    }
    fake.docs["user:b"] = {
        "_id": "user:b",
        "_rev": "1-ub",
        "type": "user",
        "name": "User B",
        "email": "b@example.com",
        "is_active": True,
        "created_at": "2026-11-30T00:00:00+00:00",
    }
    monkeypatch.setattr("app.services.auth_service.get_cloudant_client", lambda _cfg: fake)
    monkeypatch.setattr("app.repositories.transaction_repo.get_cloudant_client", lambda _cfg: fake)
    return fake


def _auth_header(user_id: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user_id)}"}


def test_create_and_get_expense_and_income(fake_tx_db: FakeTransactionCloudantClient) -> None:
    exp = client.post(
        "/transactions",
        headers=_auth_header("user:a"),
        json={
            "transaction_type": "expense",
            "title": "Lunch",
            "amount": "250.00",
            "currency": "INR",
            "category": "Food",
            "description": "Campus canteen",
            "date": "2026-11-30",
        },
    )
    assert exp.status_code == 201
    exp_data = exp.json()
    assert exp_data["amount"] == "250.00"
    assert exp_data["transaction_type"] == "expense"

    inc = client.post(
        "/transactions",
        headers=_auth_header("user:a"),
        json={
            "transaction_type": "income",
            "title": "Monthly Allowance",
            "amount": "10000",
            "currency": "INR",
            "category": "Allowance",
            "date": "2026-11-01",
        },
    )
    assert inc.status_code == 201
    assert inc.json()["amount"] == "10000.00"

    get_exp = client.get(f"/transactions/{exp_data['id']}", headers=_auth_header("user:a"))
    assert get_exp.status_code == 200
    assert get_exp.json()["title"] == "Lunch"


def test_update_and_delete_transaction(fake_tx_db: FakeTransactionCloudantClient) -> None:
    created = client.post(
        "/transactions",
        headers=_auth_header("user:a"),
        json={
            "transaction_type": "expense",
            "title": "Dinner",
            "amount": "250",
            "category": "Food",
            "date": "2026-11-30",
        },
    ).json()

    updated = client.patch(
        f"/transactions/{created['id']}",
        headers=_auth_header("user:a"),
        json={"amount": "300.50", "title": "Team Dinner"},
    )
    assert updated.status_code == 200
    assert updated.json()["amount"] == "300.50"
    assert updated.json()["title"] == "Team Dinner"

    deleted = client.delete(f"/transactions/{created['id']}", headers=_auth_header("user:a"))
    assert deleted.status_code == 204

    missing = client.get(f"/transactions/{created['id']}", headers=_auth_header("user:a"))
    assert missing.status_code == 404


def test_validation_rejects_invalid_amount_category_date_type_and_extra_fields(
    fake_tx_db: FakeTransactionCloudantClient,
) -> None:
    base = {
        "transaction_type": "expense",
        "title": "Test",
        "amount": "100.00",
        "category": "Food",
        "date": "2026-11-30",
    }
    for bad_amount in ("0", "-10", "10.123", "NaN", "Infinity", "abc"):
        r = client.post("/transactions", headers=_auth_header("user:a"), json={**base, "amount": bad_amount})
        assert r.status_code == 422

    bad_cat = client.post("/transactions", headers=_auth_header("user:a"), json={**base, "category": "Salary"})
    assert bad_cat.status_code == 422

    bad_date = client.post("/transactions", headers=_auth_header("user:a"), json={**base, "date": "30-11-2026"})
    assert bad_date.status_code == 422

    bad_type = client.post("/transactions", headers=_auth_header("user:a"), json={**base, "transaction_type": "transfer"})
    assert bad_type.status_code == 422

    client_user_id = client.post(
        "/transactions",
        headers=_auth_header("user:a"),
        json={**base, "user_id": "user:b"},
    )
    assert client_user_id.status_code == 422


def test_unauthorized_and_cross_user_isolation(fake_tx_db: FakeTransactionCloudantClient) -> None:
    unauth = client.get("/transactions")
    assert unauth.status_code == 401

    tx_b = client.post(
        "/transactions",
        headers=_auth_header("user:b"),
        json={
            "transaction_type": "expense",
            "title": "User B Private",
            "amount": "500",
            "category": "Shopping",
            "date": "2026-11-30",
        },
    ).json()

    assert client.get(f"/transactions/{tx_b['id']}", headers=_auth_header("user:a")).status_code == 404
    assert (
        client.patch(
            f"/transactions/{tx_b['id']}",
            headers=_auth_header("user:a"),
            json={"title": "Hacked"},
        ).status_code
        == 404
    )
    assert client.delete(f"/transactions/{tx_b['id']}", headers=_auth_header("user:a")).status_code == 404

    patch_owner = client.patch(
        f"/transactions/{tx_b['id']}",
        headers=_auth_header("user:b"),
        json={"user_id": "user:a"},
    )
    assert patch_owner.status_code == 422


def test_pagination_filtering_empty_list_and_exact_summary(
    fake_tx_db: FakeTransactionCloudantClient,
) -> None:
    empty = client.get("/transactions", headers=_auth_header("user:a"))
    assert empty.status_code == 200
    assert empty.json()["items"] == []

    # Exact monetary arithmetic: 0.10 + 0.20 = 0.30
    client.post(
        "/transactions",
        headers=_auth_header("user:a"),
        json={"transaction_type": "income", "title": "Inc1", "amount": "0.10", "category": "Other", "date": "2026-11-01"},
    )
    client.post(
        "/transactions",
        headers=_auth_header("user:a"),
        json={"transaction_type": "income", "title": "Inc2", "amount": "0.20", "category": "Other", "date": "2026-11-02"},
    )
    client.post(
        "/transactions",
        headers=_auth_header("user:a"),
        json={"transaction_type": "expense", "title": "Exp1", "amount": "0.05", "category": "Food", "date": "2026-11-03"},
    )

    summary = client.get("/transactions/summary", headers=_auth_header("user:a"))
    assert summary.status_code == 200
    assert summary.json() == {
        "currency": "INR",
        "total_income": "0.30",
        "total_expenses": "0.05",
        "balance": "0.25",
        "transaction_count": 3,
    }

    page1 = client.get("/transactions?limit=2", headers=_auth_header("user:a"))
    assert page1.status_code == 200
    assert len(page1.json()["items"]) == 2
    bm = page1.json()["next_bookmark"]
    assert bm is not None

    page2 = client.get(f"/transactions?limit=2&bookmark={bm}", headers=_auth_header("user:a"))
    assert page2.status_code == 200
    assert len(page2.json()["items"]) == 1

    filtered = client.get("/transactions?transaction_type=expense&category=Food", headers=_auth_header("user:a"))
    assert filtered.status_code == 200
    assert len(filtered.json()["items"]) == 1


def test_cloudant_conflict_and_unavailable_handling(fake_tx_db: FakeTransactionCloudantClient) -> None:
    created = client.post(
        "/transactions",
        headers=_auth_header("user:a"),
        json={"transaction_type": "expense", "title": "Coffee", "amount": "50", "category": "Food", "date": "2026-11-30"},
    ).json()

    fake_tx_db.fail_with_conflict = True
    conflict = client.patch(
        f"/transactions/{created['id']}",
        headers=_auth_header("user:a"),
        json={"amount": "60"},
    )
    assert conflict.status_code == 409

    fake_tx_db.fail_with_conflict = False
    fake_tx_db.fail_with_error = True
    unavail = client.get("/transactions", headers=_auth_header("user:a"))
    assert unavail.status_code == 503
    assert "cloudant-down" not in unavail.text


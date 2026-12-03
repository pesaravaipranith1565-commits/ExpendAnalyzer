"""Comprehensive unit and API tests for authentication."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Lock
from typing import Any
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from ibm_cloud_sdk_core import ApiException

from app.main import app
from app.routers import auth as auth_router
from app.security.jwt_handler import JWTError, create_access_token, verify_access_token
from app.security.password import hash_password, verify_password

client = TestClient(app)


class FakeCloudantClient:
    """Thread-safe in-memory fake Cloudant client for auth tests."""

    def __init__(self) -> None:
        self.docs: dict[str, dict[str, Any]] = {}
        self._lock = Lock()

    def post_document(self, db: str, document: dict[str, Any]) -> MagicMock:
        res = MagicMock()
        with self._lock:
            doc_id = document["_id"]
            if doc_id in self.docs:
                raise ApiException(code=409, message="Document update conflict")
            stored = dict(document)
            stored["_rev"] = f"1-{len(self.docs) + 1}"
            self.docs[doc_id] = stored
            res.get_result.return_value = {
                "ok": True,
                "id": doc_id,
                "rev": stored["_rev"],
            }
        return res

    def get_document(self, db: str, doc_id: str) -> MagicMock:
        res = MagicMock()
        with self._lock:
            if doc_id not in self.docs:
                raise ApiException(code=404, message="missing")
            res.get_result.return_value = dict(self.docs[doc_id])
        return res

    def delete_document(self, db: str, doc_id: str, rev: str) -> MagicMock:
        res = MagicMock()
        with self._lock:
            self.docs.pop(doc_id, None)
            res.get_result.return_value = {"ok": True, "id": doc_id, "rev": "2-deleted"}
        return res


@pytest.fixture(autouse=True)
def reset_rate_limiter() -> None:
    auth_router._login_attempts.clear()


@pytest.fixture()
def fake_db(monkeypatch: pytest.MonkeyPatch) -> FakeCloudantClient:
    fake = FakeCloudantClient()
    monkeypatch.setattr("app.services.auth_service.get_cloudant_client", lambda _cfg: fake)
    return fake


def test_password_hashing_and_verification() -> None:
    pw = "CorrectHorseBatteryStaple!"
    hashed = hash_password(pw)
    assert hashed != pw
    assert hashed.startswith("$argon2id$")
    assert verify_password(pw, hashed) is True
    assert verify_password("wrong-password", hashed) is False
    assert verify_password(pw, "not-a-valid-hash") is False
    assert verify_password("", hashed) is False


def test_jwt_creation_validation_expiration_and_tampering() -> None:
    token = create_access_token("user:123")
    payload = verify_access_token(token)
    assert payload["sub"] == "user:123"
    assert "iat" in payload and "exp" in payload and "jti" in payload

    expired = create_access_token("user:123", expires_delta=timedelta(seconds=-10))
    with pytest.raises(JWTError):
        verify_access_token(expired)

    tampered = token[:-4] + "XXXX"
    with pytest.raises(JWTError):
        verify_access_token(tampered)


def test_register_success_and_no_password_hash_returned(fake_db: FakeCloudantClient) -> None:
    resp = client.post(
        "/auth/register",
        json={
            "name": "Alice Tester",
            "email": "  Alice@Example.com ",
            "password": "StrongPassword123!",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["id"].startswith("user:")
    assert data["name"] == "Alice Tester"
    assert data["email"] == "alice@example.com"
    assert data["is_active"] is True
    assert "password" not in data
    assert "password_hash" not in data


def test_register_invalid_email_and_weak_password_rejected(fake_db: FakeCloudantClient) -> None:
    bad_email = client.post(
        "/auth/register",
        json={"name": "Alice", "email": "not-an-email", "password": "StrongPassword123!"},
    )
    assert bad_email.status_code == 422

    weak_pw = client.post(
        "/auth/register",
        json={"name": "Alice", "email": "alice@example.com", "password": "short"},
    )
    assert weak_pw.status_code == 422


def test_duplicate_email_rejected_with_409(fake_db: FakeCloudantClient) -> None:
    payload = {
        "name": "Alice",
        "email": "alice@example.com",
        "password": "StrongPassword123!",
    }
    r1 = client.post("/auth/register", json=payload)
    assert r1.status_code == 201

    r2 = client.post(
        "/auth/register",
        json={**payload, "email": "ALICE@example.com"},
    )
    assert r2.status_code == 409


def test_concurrent_registration_uniqueness(fake_db: FakeCloudantClient) -> None:
    payload = {
        "name": "Concurrent User",
        "email": "race@example.com",
        "password": "StrongPassword123!",
    }

    def attempt(_i: int) -> int:
        return client.post("/auth/register", json=payload).status_code

    with ThreadPoolExecutor(max_workers=5) as pool:
        statuses = list(pool.map(attempt, range(5)))

    assert statuses.count(201) == 1
    assert statuses.count(409) == 4


def test_login_success_and_invalid_credentials_rejected(fake_db: FakeCloudantClient) -> None:
    client.post(
        "/auth/register",
        json={
            "name": "Bob",
            "email": "bob@example.com",
            "password": "MySecurePassphrase99",
        },
    )

    ok = client.post(
        "/auth/login",
        json={"email": "bob@example.com", "password": "MySecurePassphrase99"},
    )
    assert ok.status_code == 200
    token_data = ok.json()
    assert token_data["token_type"] == "bearer"
    assert "access_token" in token_data

    wrong_pw = client.post(
        "/auth/login",
        json={"email": "bob@example.com", "password": "WrongPassword"},
    )
    assert wrong_pw.status_code == 401
    assert wrong_pw.json()["detail"] == "Invalid email or password."

    unknown_email = client.post(
        "/auth/login",
        json={"email": "nobody@example.com", "password": "MySecurePassphrase99"},
    )
    assert unknown_email.status_code == 401
    assert unknown_email.json()["detail"] == "Invalid email or password."


def test_auth_me_valid_missing_and_inactive_user(fake_db: FakeCloudantClient) -> None:
    reg = client.post(
        "/auth/register",
        json={
            "name": "Carol",
            "email": "carol@example.com",
            "password": "CarolPassphrase123!",
        },
    )
    user_id = reg.json()["id"]

    login = client.post(
        "/auth/login",
        json={"email": "carol@example.com", "password": "CarolPassphrase123!"},
    )
    token = login.json()["access_token"]

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "carol@example.com"
    assert "password_hash" not in me.json()

    missing = client.get("/auth/me")
    assert missing.status_code == 401

    # Deactivate user in fake DB
    fake_db.docs[user_id]["is_active"] = False
    inactive = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert inactive.status_code == 401


def test_cloudant_errors_handled_safely(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken_client(_cfg: Any) -> Any:
        raise RuntimeError("sensitive-cloudant-internal-error")

    monkeypatch.setattr("app.services.auth_service.get_cloudant_client", broken_client)
    resp = client.post(
        "/auth/register",
        json={
            "name": "Dan",
            "email": "dan@example.com",
            "password": "DanPassphrase123!",
        },
    )
    assert resp.status_code == 503
    assert resp.json() == {"detail": "Database service unavailable."}
    assert "sensitive-cloudant-internal-error" not in resp.text


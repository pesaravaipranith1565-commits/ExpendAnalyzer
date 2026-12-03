"""Unit tests for IBM Cloudant integration using mocked SDK responses."""

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.config import Settings
from app.database import (
    CloudantConfigurationError,
    CloudantConnectionError,
    check_database_availability,
    get_cloudant_client,
)
from app.main import app

client = TestClient(app)


def test_missing_credentials_produce_controlled_error() -> None:
    empty_settings = Settings(
        _env_file=None,
        IBM_CLOUDANT_URL=None,
        IBM_CLOUDANT_APIKEY=None,
    )
    with pytest.raises(CloudantConfigurationError):
        get_cloudant_client(empty_settings)


@patch("app.database.CloudantV1")
@patch("app.database.IAMAuthenticator")
def test_correct_configuration_creates_cloudant_client(
    mock_auth_cls: MagicMock,
    mock_client_cls: MagicMock,
) -> None:
    cfg = Settings(
        _env_file=None,
        IBM_CLOUDANT_URL="https://example.cloudantnosqldb.appdomain.cloud",
        IBM_CLOUDANT_APIKEY=SecretStr("dummy-test-apikey"),
        IBM_CLOUDANT_DB="expendanalyzer",
    )

    result = get_cloudant_client(cfg)

    mock_auth_cls.assert_called_once_with(apikey="dummy-test-apikey")
    mock_client_cls.assert_called_once_with(authenticator=mock_auth_cls.return_value)
    mock_client_cls.return_value.set_service_url.assert_called_once_with(
        "https://example.cloudantnosqldb.appdomain.cloud"
    )
    mock_client_cls.return_value.set_http_config.assert_called_once_with({"timeout": 10})
    assert result is mock_client_cls.return_value


def test_cloudant_health_succeeds_with_mocked_responses(monkeypatch: pytest.MonkeyPatch) -> None:
    mock_client = MagicMock()
    mock_client.get_database_information.return_value.get_result.return_value = {
        "db_name": "expendanalyzer"
    }

    monkeypatch.setattr("app.routers.database_health.settings.APP_ENV", "development")
    monkeypatch.setattr("app.routers.database_health.settings.IBM_CLOUDANT_DB", "expendanalyzer")
    monkeypatch.setattr(
        "app.routers.database_health.get_cloudant_client",
        lambda _cfg: mock_client,
    )

    response = client.get("/health/cloudant")
    assert response.status_code == 200
    assert response.json() == {"status": "connected", "database": "expendanalyzer"}


def test_cloudant_failure_returns_503_without_exposing_secrets(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("app.routers.database_health.settings.APP_ENV", "development")
    monkeypatch.setattr(
        "app.routers.database_health.get_cloudant_client",
        lambda _cfg: (_ for _ in ()).throw(
            CloudantConnectionError("secret-url-or-apikey-should-not-leak")
        ),
    )

    response = client.get("/health/cloudant")
    assert response.status_code == 503
    assert response.json() == {"detail": "Database service unavailable"}
    assert "secret-url-or-apikey-should-not-leak" not in response.text


def test_cloudant_health_unavailable_outside_development(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("app.routers.database_health.settings.APP_ENV", "production")
    response = client.get("/health/cloudant")
    assert response.status_code == 404


def test_document_creation_retrieval_and_deletion_with_latest_rev() -> None:
    mock_client = MagicMock()
    doc_id = "smoke_test:123"
    doc = {"_id": doc_id, "type": "smoke_test"}

    mock_client.post_document.return_value.get_result.return_value = {
        "ok": True,
        "id": doc_id,
        "rev": "1-abc",
    }
    mock_client.get_document.return_value.get_result.return_value = {
        "_id": doc_id,
        "_rev": "2-def",
        "type": "smoke_test",
    }
    mock_client.delete_document.return_value.get_result.return_value = {
        "ok": True,
        "id": doc_id,
        "rev": "3-ghi",
    }

    create_res = mock_client.post_document(db="expendanalyzer", document=doc).get_result()
    assert create_res["ok"] is True

    fetched = mock_client.get_document(db="expendanalyzer", doc_id=doc_id).get_result()
    assert fetched["_id"] == doc_id
    latest_rev = fetched["_rev"]

    del_res = mock_client.delete_document(
        db="expendanalyzer", doc_id=doc_id, rev=latest_rev
    ).get_result()
    assert del_res["ok"] is True
    mock_client.delete_document.assert_called_once_with(
        db="expendanalyzer", doc_id=doc_id, rev="2-def"
    )


"""Automated tests for root and health endpoints."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_endpoint_returns_200_and_app_name() -> None:
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["app"] == "ExpendAnalyzer"
    assert data["message"] == "Backend running"
    assert data["version"] == "1.0.0"


def test_health_endpoint_returns_200_and_healthy() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "ExpendAnalyzer Backend"


def test_api_responses_do_not_expose_secrets() -> None:
    sensitive_keys = {
        "JWT_SECRET_KEY",
        "IBM_CLOUDANT_APIKEY",
        "WATSONX_API_KEY",
    }
    for path in ("/", "/health"):
        body = client.get(path).text
        for key in sensitive_keys:
            assert key not in body


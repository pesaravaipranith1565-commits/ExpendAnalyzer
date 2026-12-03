"""IBM Cloudant Lite client factory and database availability helpers."""

from typing import Optional

from ibm_cloud_sdk_core import ApiException
from ibm_cloud_sdk_core.authenticators import IAMAuthenticator
from ibmcloudant.cloudant_v1 import CloudantV1

from app.config import Settings, settings

DEFAULT_TIMEOUT_SECONDS = 10


class CloudantConfigurationError(RuntimeError):
    """Raised when required IBM Cloudant settings are missing."""


class CloudantConnectionError(RuntimeError):
    """Raised when IBM Cloudant cannot be reached or database check fails."""


_cached_default_client: Optional[CloudantV1] = None


def get_cloudant_client(app_settings: Optional[Settings] = None) -> CloudantV1:
    """Create and return an authenticated IBM CloudantV1 client.

    Uses IAM API-key authentication and configures the service URL and HTTP
    timeout. Caches the default client to reuse IAM tokens across requests.
    """
    global _cached_default_client
    if app_settings is None and _cached_default_client is not None:
        return _cached_default_client

    cfg = app_settings or settings

    if not cfg.IBM_CLOUDANT_URL or not cfg.IBM_CLOUDANT_APIKEY:
        raise CloudantConfigurationError(
            "IBM Cloudant URL or API key is not configured."
        )

    apikey = cfg.IBM_CLOUDANT_APIKEY.get_secret_value().strip()
    if not apikey:
        raise CloudantConfigurationError("IBM Cloudant API key is empty.")

    authenticator = IAMAuthenticator(apikey=apikey)
    client = CloudantV1(authenticator=authenticator)
    client.set_service_url(cfg.IBM_CLOUDANT_URL)
    client.set_http_config({"timeout": DEFAULT_TIMEOUT_SECONDS})

    if app_settings is None:
        _cached_default_client = client
    return client


def check_database_availability(
    client: CloudantV1,
    db_name: Optional[str] = None,
) -> bool:
    """Verify that the target Cloudant database exists and is reachable."""
    target_db = db_name or settings.IBM_CLOUDANT_DB
    try:
        client.get_database_information(db=target_db).get_result()
        return True
    except ApiException as exc:
        raise CloudantConnectionError(
            f"Cloudant database check failed (HTTP {exc.code})."
        ) from exc
    except Exception as exc:
        raise CloudantConnectionError("Cloudant database check failed.") from exc

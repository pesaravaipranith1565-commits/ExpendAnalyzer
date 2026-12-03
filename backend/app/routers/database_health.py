"""Development-only database health check router."""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.config import settings
from app.database import (
    CloudantConfigurationError,
    CloudantConnectionError,
    check_database_availability,
    get_cloudant_client,
)

router = APIRouter(tags=["Database Health"])


class CloudantHealthResponse(BaseModel):
    """Response model for the Cloudant health endpoint."""

    status: str
    database: str


@router.get("/health/cloudant", response_model=CloudantHealthResponse)
def cloudant_health_check() -> CloudantHealthResponse:
    """Verify IBM Cloudant Lite connectivity in local development only."""
    if settings.APP_ENV != "development":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Not found",
        )

    try:
        client = get_cloudant_client(settings)
        check_database_availability(client, settings.IBM_CLOUDANT_DB)
    except (CloudantConfigurationError, CloudantConnectionError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service unavailable",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service unavailable",
        ) from exc

    return CloudantHealthResponse(
        status="connected",
        database=settings.IBM_CLOUDANT_DB,
    )


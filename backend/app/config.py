"""Application configuration using Pydantic Settings."""

from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Typed application settings loaded from backend/.env."""

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )

    # Application
    APP_NAME: str = "ExpendAnalyzer"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_HOST: str = "127.0.0.1"
    API_PORT: int = Field(default=8000, ge=1, le=65535)
    FRONTEND_URL: str = "http://localhost:5173"

    # IBM Cloudant Lite (optional at startup; integrated in Step 3)
    IBM_CLOUDANT_URL: Optional[str] = None
    IBM_CLOUDANT_APIKEY: Optional[SecretStr] = None
    IBM_CLOUDANT_DB: str = "expendanalyzer"

    # IBM watsonx.ai / Granite (optional at startup; integrated later)
    WATSONX_API_KEY: Optional[SecretStr] = None
    WATSONX_PROJECT_ID: Optional[str] = None
    WATSONX_URL: Optional[str] = None
    GRANITE_MODEL_ID: Optional[str] = None

    # Security / JWT
    JWT_SECRET_KEY: Optional[SecretStr] = None
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, ge=1, le=1440)

    @field_validator("APP_ENV")
    @classmethod
    def validate_app_env(cls, value: str) -> str:
        allowed = {"development", "testing", "staging", "production"}
        normalized = value.strip().lower()
        if normalized not in allowed:
            raise ValueError(f"APP_ENV must be one of {sorted(allowed)}")
        return normalized

    @field_validator("FRONTEND_URL")
    @classmethod
    def validate_frontend_url(cls, value: str) -> str:
        cleaned = value.strip().rstrip("/")
        if not cleaned.startswith(("http://", "https://")):
            raise ValueError("FRONTEND_URL must start with http:// or https://")
        return cleaned

    @field_validator("IBM_CLOUDANT_URL")
    @classmethod
    def validate_cloudant_url(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip().rstrip("/")
        if not cleaned:
            return None
        if not cleaned.startswith(("https://", "http://")):
            raise ValueError("IBM_CLOUDANT_URL must start with https:// or http://")
        return cleaned


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()


settings = get_settings()


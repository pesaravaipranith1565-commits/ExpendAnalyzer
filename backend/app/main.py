"""FastAPI application entry point for ExpendAnalyzer."""

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.config import settings
from app.logging_config import configure_logging
from app.routers.ai import router as ai_router
from app.routers.analytics import router as analytics_router
from app.routers.auth import router as auth_router
from app.routers.budgets import router as budgets_router
from app.routers.categories import router as categories_router
from app.routers.database_health import router as database_health_router
from app.routers.features import router as features_router
from app.routers.transactions import router as transactions_router


class RootResponse(BaseModel):
    """Response model for the root endpoint."""

    app: str
    message: str
    version: str


class HealthResponse(BaseModel):
    """Response model for the health check endpoint."""

    status: str
    service: str


logger = configure_logging(debug=settings.DEBUG)

app = FastAPI(
    title="ExpendAnalyzer API",
    description="AI-Powered Expense Tracking and Financial Analysis Backend",
    version="1.0.0",
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Attach standard security headers to every API response."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Centralized fallback handler that never leaks internal details or secrets."""
    logger.error("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected internal error occurred."},
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL,
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(database_health_router)
app.include_router(auth_router)
app.include_router(transactions_router)
app.include_router(categories_router)
app.include_router(budgets_router)
app.include_router(analytics_router)
app.include_router(ai_router)
app.include_router(features_router)

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
if STATIC_DIR.is_dir():
    assets_dir = STATIC_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    _API_PREFIXES = (
        "auth/",
        "transactions",
        "categories",
        "budgets",
        "analytics",
        "ai/",
        "features",
        "health",
        "docs",
        "redoc",
        "openapi.json",
    )

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str) -> FileResponse:
        if full_path.startswith(_API_PREFIXES):
            raise HTTPException(status_code=404, detail="Not Found")
        candidate = STATIC_DIR / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(STATIC_DIR / "index.html")


@app.get("/", response_model=RootResponse, tags=["System"])
def read_root() -> RootResponse:
    """Return basic application metadata."""
    return RootResponse(
        app=settings.APP_NAME,
        message="Backend running",
        version="1.0.0",
    )


@app.get("/health", response_model=HealthResponse, tags=["System"])
def health_check() -> HealthResponse:
    """Return service health status."""
    return HealthResponse(
        status="healthy",
        service="ExpendAnalyzer Backend",
    )


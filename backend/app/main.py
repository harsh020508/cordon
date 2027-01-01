"""Cordon FastAPI application — Group G12 (A.Y. 2026–27)."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import settings
from app.limiter import limiter
from app.ml_service import ml_service
from app.routers import (
    admin,
    analysis,
    assessments,
    auth,
    dashboard,
    datasets,
    deepfake,
    detection,
    gamification,
    models,
    modules,
    resources,
    scenarios,
    threats,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    ml_service.load()
    try:
        from app.training_queue import recover_pending_runs

        recover_pending_runs()
    except Exception:  # noqa: BLE001 - startup must not fail if storage is not ready
        pass
    if settings.environment != "test":
        try:
            from app.database import SessionLocal
            from app.ml_training import ensure_bundled_models

            with SessionLocal() as db:
                ensure_bundled_models(db)
        except Exception:  # noqa: BLE001 - startup must not fail if storage is not ready
            pass
    yield


app = FastAPI(
    title="Cordon API",
    description="Social-engineering awareness simulator, ML threat analyser and deepfake awareness lab. Group G12 (A.Y. 2026–27).",
    version="2.0.0",
    lifespan=lifespan,
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.middleware("http")
async def security_and_size_middleware(request: Request, call_next):
    content_length = request.headers.get("content-length")
    if content_length and content_length.isdigit() and int(content_length) > settings.max_body_bytes:
        return JSONResponse(
            status_code=413,
            content={"error": {"code": "PAYLOAD_TOO_LARGE", "message": "Request body is too large."}},
        )
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
    return response


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    if isinstance(exc.detail, dict) and "code" in exc.detail:
        payload = exc.detail
    else:
        payload = {"code": "HTTP_ERROR", "message": str(exc.detail)}
    return JSONResponse(status_code=exc.status_code, content={"error": payload})


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    fields: dict[str, str] = {}
    for err in exc.errors():
        loc = ".".join(str(p) for p in err["loc"] if p != "body") or "body"
        fields[loc] = err["msg"]
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Check the highlighted fields and try again.",
                "fields": fields,
            }
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    if settings.environment == "development":
        return JSONResponse(
            status_code=500,
            content={"error": {"code": "INTERNAL_ERROR", "message": type(exc).__name__}},
        )
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL_ERROR", "message": "Something went wrong. Try again later."}},
    )


@app.get("/api/v1/health")
def health():
    return {
        "status": "ok",
        "model_loaded": ml_service.available,
        "rf_model_loaded": ml_service.rf_payload is not None,
    }


app.include_router(auth.router)
app.include_router(scenarios.router)
app.include_router(dashboard.router)
app.include_router(gamification.router)
app.include_router(deepfake.router)
app.include_router(analysis.router)
app.include_router(resources.router)
app.include_router(admin.router)
app.include_router(datasets.router)
app.include_router(models.router)
app.include_router(models.catalog_router)
app.include_router(detection.router)
app.include_router(threats.router)
app.include_router(assessments.router)
app.include_router(modules.router)

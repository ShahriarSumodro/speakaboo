"""
Speakaboo Backend - FastAPI Application Entry Point

Implements tight CORS, request size enforcement, rate limiting, and structured logging.
"""

import logging
import time
from collections import deque
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Request, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
import os
from pathlib import Path
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.config import load_settings, validate_providers
from backend.routes import health, auth, characters, conversation, usage, learning, payment, privacy, debug, telemetry as telemetry_routes, owner, ielts_speaking, ielts_writing, ielts_listening, ielts_reading, ielts_drills, exams, course, progress, group_chat, device, avatar
from backend.engine.account.telemetry import telemetry
from backend.engine.ielts.rubric_scoring import ScoringUnavailable
from backend.engine.account.auth_token import assert_secret_configured, verify_device_token
from backend.engine.account.rate_limit import RateLimiter
from backend.engine.account.testing_mode import unlimited

# Ring buffer of last 30 HTTP requests for /api/debug/last_requests
_last_requests: deque[dict] = deque(maxlen=30)


def get_last_requests() -> list[dict]:
    """Return the last 30 HTTP request diagnostic records."""
    return list(_last_requests)

# Load settings
settings = load_settings()

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.server.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("speakaboo")

_limiter = RateLimiter()
MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB maximum upload


def _user_of(request: Request) -> Optional[str]:
    """The signed-in learner of this request, if its token is valid (anonymous otherwise)."""
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        return None
    try:
        return verify_device_token(header[7:].strip())["sub"]
    except Exception:  # noqa: BLE001 - a bad token is simply counted as anonymous; the route itself will reject it
        return None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown."""
    logger.info("Speakaboo backend starting up")
    # Strict startup validation: enforce real providers and valid keys/models in normal mode
    validate_providers(settings)
    assert_secret_configured(settings.server.debug or settings.server.test_mode)
    logger.info(f"STT provider: {settings.stt.provider} ({settings.stt.model})")
    logger.info(f"LLM provider: {settings.llm.provider} ({settings.llm.model})")
    logger.info(f"TTS provider: {settings.tts.provider} ({settings.tts.model})")
    logger.info(f"Database: {settings.database.url}")
    logger.info(f"Safety enabled: {settings.safety.enabled}")
    logger.info(f"Feature flags: constructive_criticism_mode={settings.features.constructive_criticism_mode}")
    yield
    logger.info("Speakaboo backend shutting down")


app = FastAPI(
    title="Speakaboo API",
    description="English Speaking Companion API for kids, students, and university learners in Bangladesh",
    version="0.2.0",
    lifespan=lifespan,
)

# Allowed CORS origins
allowed_origins = [
    "http://localhost:8000",
    "http://localhost:3000",
    "http://localhost:8081",  # Expo web (npx expo start --web)
    "http://127.0.0.1:8000",
    "http://127.0.0.1:8081",
    "http://10.0.2.2:8000",
    *[o.strip() for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip()],  # the deployed website
]
if settings.server.debug or settings.server.test_mode:
    allowed_origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "X-Requested-With"],
)


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    """Enforce request size limits and client rate limiting."""
    # 1. Request size limit
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > MAX_CONTENT_LENGTH:
        return JSONResponse(
            status_code=413,
            content={
                "error": "payload_too_large",
                "message": f"Upload exceeds maximum allowable limit of {MAX_CONTENT_LENGTH // (1024 * 1024)}MB.",
            },
        )

    # 2. Rate limiting (bypassed in test mode and in owner testing mode). Per signed-in learner, not per network address.
    if not settings.server.test_mode and not unlimited():
        client_ip = request.client.host if request.client else "unknown"
        if not _limiter.check(_user_of(request), client_ip):
            return JSONResponse(
                status_code=429,
                content={
                    "error": "rate_limit_exceeded",
                    "message": "Too many requests. Please wait a moment before trying again.",
                },
                headers={"Retry-After": "10"},
            )

    # 3. Log request timing and capture to ring buffer
    start = time.time()
    response = await call_next(request)
    duration_ms = (time.time() - start) * 1000
    _last_requests.append({
        "timestamp": time.time(),
        "method": request.method,
        "path": request.url.path,
        "status_code": response.status_code,
        "duration_ms": round(duration_ms, 1),
        "content_length": int(content_length) if content_length and content_length.isdigit() else 0,
    })
    logger.info(
        f"{request.method} {request.url.path} → {response.status_code} ({duration_ms:.0f}ms)"
    )
    if response.status_code in (401, 404, 422):
        logger.warning(f"HTTP {response.status_code} on {request.method} {request.url.path}")
    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Log exact 422 validation errors (without secrets) before returning FastAPI 422."""
    logger.warning(f"422 ValidationError on {request.method} {request.url.path}: {exc.errors()}")
    return JSONResponse(status_code=422, content={"detail": jsonable_encoder(exc.errors())})


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Log 401/404/etc HTTPExceptions with reason."""
    if exc.status_code in (401, 403, 404):
        logger.warning(f"HTTP {exc.status_code} on {request.method} {request.url.path}: {exc.detail}")
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail}, headers=exc.headers)


@app.exception_handler(ScoringUnavailable)
async def scoring_unavailable_handler(request: Request, exc: ScoringUnavailable):
    """AI marking failed: tell the learner honestly instead of showing a fake band."""
    logger.warning("Scoring unavailable on %s: %s", request.url.path, exc)
    return JSONResponse(status_code=503, content={"detail": str(exc), "code": "scoring_unavailable"})


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch-all exception handler. Never leak internal errors to client."""
    import traceback
    tb = traceback.format_exc()
    logger.error(f"Unhandled error on {request.method} {request.url.path}: {exc}\n{tb}")
    telemetry.record_crash(
        error_type=type(exc).__name__,
        message=str(exc),
        stack_trace=tb,
        endpoint=f"{request.method} {request.url.path}",
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_error",
            "message": "Something went wrong. Please try again.",
        },
    )


# --- Register Routes ---
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(characters.router)
app.include_router(conversation.router)
app.include_router(usage.router)
app.include_router(learning.router)
app.include_router(payment.router)
app.include_router(privacy.router)
app.include_router(debug.router)
app.include_router(telemetry_routes.router)
app.include_router(owner.router)
app.include_router(ielts_speaking.router)
app.include_router(ielts_writing.router)
app.include_router(ielts_listening.router)
app.include_router(ielts_reading.router)
app.include_router(ielts_drills.router)
app.include_router(exams.router)
app.include_router(course.router)
app.include_router(progress.router)
app.include_router(group_chat.router)
app.include_router(device.router)
app.include_router(avatar.router)


# ---- The website: the same app, exported for the web (`npm run build:web` in app/), served by this server.
# API routes above win; any other path returns the app so deep links like /journey work after a refresh.
WEB_DIST_DIR = Path(os.environ.get("WEB_DIST_DIR", Path(__file__).resolve().parent.parent / "app" / "dist"))


class _SpaFiles(StaticFiles):
    async def get_response(self, path: str, scope):
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            is_api = path.replace("\\", "/").startswith("api/")
            if exc.status_code == 404 and not is_api:
                return await super().get_response("index.html", scope)
            if is_api and exc.status_code == 405:
                raise StarletteHTTPException(status_code=404) from exc  # an unknown API route, whatever the method
            raise


if (WEB_DIST_DIR / "index.html").exists():
    app.mount("/", _SpaFiles(directory=WEB_DIST_DIR, html=True), name="web")

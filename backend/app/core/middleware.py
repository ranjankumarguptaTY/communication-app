"""Security headers, request ids, compression, slow-request logging and CORS."""

import logging
import time
import uuid

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.core.config import get_settings

logger = logging.getLogger("rhetora.http")

# Requests slower than this are logged as warnings so slow endpoints get noticed.
# AI-scored endpoints call an external model and are expected to take longer.
SLOW_REQUEST_MS = 500.0
SLOW_AI_REQUEST_MS = 8000.0
AI_PATH_MARKERS = ("/submit", "/answer", "/answers/", "/interviews")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), geolocation=(), microphone=(self)",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
}


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        started = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - started) * 1000
        for header, value in SECURITY_HEADERS.items():
            response.headers.setdefault(header, value)
        if get_settings().is_production:
            response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
        response.headers["X-Request-ID"] = request_id
        response.headers["Server-Timing"] = f"app;dur={elapsed_ms:.1f}"
        path = request.url.path
        budget = SLOW_AI_REQUEST_MS if any(m in path for m in AI_PATH_MARKERS) else SLOW_REQUEST_MS
        log = logger.warning if elapsed_ms > budget else logger.info
        log(
            "%s %s -> %s (%.1f ms)%s rid=%s",
            request.method,
            path,
            response.status_code,
            elapsed_ms,
            " SLOW" if elapsed_ms > budget else "",
            request_id,
        )
        return response


def register_middleware(app: FastAPI) -> None:
    settings = get_settings()
    app.add_middleware(GZipMiddleware, minimum_size=1024)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID", "X-Course"],
        expose_headers=["Server-Timing", "X-Request-ID"],
        max_age=600,
    )

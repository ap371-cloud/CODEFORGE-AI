from __future__ import annotations

import secrets
import threading
import time
import uuid
from collections import defaultdict, deque
from urllib.parse import urlsplit

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from .logging import get_logger

logger = get_logger("codeforge.http")

MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

# Endpoints that compile, clone, or run code. Limiting them separately keeps a
# browser refresh loop from burning the same budget as ordinary writes.
HEAVY_PATHS = (
    "/api/repositories",
    "/api/discovery",
    "/api/tasks/",
    "/api/validation/",
    "/api/harbor/",
    "/api/reports/",
)

SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "font-src 'self'; "
        "connect-src 'self'; "
        "object-src 'none'; "
        "base-uri 'none'; "
        "form-action 'self'; "
        "frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


def error_response(code: str, message: str, status_code: int, details: dict | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "details": details}},
    )


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        request.state.request_id = request_id
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            logger.exception(
                "request failed",
                extra={
                    "context": {
                        "request_id": request_id,
                        "method": request.method,
                        "path": request.url.path,
                        "duration_ms": round((time.perf_counter() - started) * 1000, 1),
                    }
                },
            )
            raise
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "request",
            extra={
                "context": {
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 1),
                }
            },
        )
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        for header, value in SECURITY_HEADERS.items():
            response.headers.setdefault(header, value)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, max_bytes: int):
        super().__init__(app)
        self.max_bytes = max_bytes

    async def dispatch(self, request: Request, call_next) -> Response:
        declared = request.headers.get("content-length")
        if declared:
            try:
                too_large = int(declared) > self.max_bytes
            except ValueError:
                too_large = False
            if too_large:
                return error_response(
                    "request_too_large",
                    f"Request body exceeds the {self.max_bytes} byte limit.",
                    413,
                )
        return await call_next(request)


class OriginGuardMiddleware(BaseHTTPMiddleware):
    """Reject cross-site state changes.

    Browser form posts always carry an Origin header, so an Origin that does not
    match the Host serving the app is treated as CSRF. Non-browser clients such
    as curl send no Origin and stay unaffected.
    """

    def __init__(self, app, allowed_origins: list[str] | None = None):
        super().__init__(app)
        self.allowed_origins = {origin.rstrip("/") for origin in (allowed_origins or [])}

    def _is_trusted(self, origin: str, request: Request) -> bool:
        if origin in self.allowed_origins:
            return True
        parsed = urlsplit(origin)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            return False
        host = request.headers.get("host", "")
        return parsed.netloc == host

    async def dispatch(self, request: Request, call_next) -> Response:
        origin = request.headers.get("origin")
        if request.method in MUTATING_METHODS and origin and not self._is_trusted(origin, request):
            logger.warning(
                "cross-origin request rejected",
                extra={"context": {"origin": origin, "path": request.url.path}},
            )
            return error_response(
                "cross_origin_rejected",
                "This request did not come from the CodeForge UI. Cross-site changes are blocked.",
                403,
            )
        return await call_next(request)


class ApiTokenMiddleware(BaseHTTPMiddleware):
    """Optional shared-token gate for deployments that leave loopback."""

    def __init__(self, app, token: str | None):
        super().__init__(app)
        self.token = token or None

    async def dispatch(self, request: Request, call_next) -> Response:
        if not self.token or not request.url.path.startswith("/api/"):
            return await call_next(request)
        if request.url.path == "/api/health":
            return await call_next(request)
        provided = request.headers.get("X-API-Token", "")
        authorization = request.headers.get("authorization", "")
        if not provided and authorization.lower().startswith("bearer "):
            provided = authorization[7:].strip()
        if not provided or not secrets.compare_digest(provided, self.token):
            return error_response(
                "unauthorized",
                "This API requires a token. Set CODEFORGE_API_TOKEN on the server and store the same value in the browser.",
                401,
            )
        return await call_next(request)


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, per_minute: int, heavy_per_minute: int):
        super().__init__(app)
        self.per_minute = per_minute
        self.heavy_per_minute = heavy_per_minute
        self._hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    @staticmethod
    def _is_heavy(path: str) -> bool:
        return path == "/api/discovery" or any(path.startswith(prefix) for prefix in HEAVY_PATHS)

    def _consume(self, key: tuple[str, str], limit: int) -> int | None:
        now = time.monotonic()
        with self._lock:
            if len(self._hits) > 5000:
                for stale in [item for item, bucket in self._hits.items() if not bucket]:
                    self._hits.pop(stale, None)
            bucket = self._hits[key]
            while bucket and now - bucket[0] > 60:
                bucket.popleft()
            if len(bucket) >= limit:
                return max(1, int(60 - (now - bucket[0])) + 1)
            bucket.append(now)
            return None

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.method in MUTATING_METHODS:
            client = request.client.host if request.client else "unknown"
            heavy = self._is_heavy(request.url.path)
            key = (client, "heavy" if heavy else "write")
            retry_after = self._consume(key, self.heavy_per_minute if heavy else self.per_minute)
            if retry_after is not None:
                return JSONResponse(
                    status_code=429,
                    content={
                        "error": {
                            "code": "rate_limited",
                            "message": f"Too many requests. Try again in {retry_after} seconds.",
                            "details": {"retry_after": retry_after},
                        }
                    },
                    headers={"Retry-After": str(retry_after)},
                )
        return await call_next(request)

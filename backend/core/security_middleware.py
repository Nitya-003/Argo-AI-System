"""HTTP security headers and sliding-window rate-limiting middleware."""

from collections import defaultdict, deque
import math
import threading
import time
from typing import Deque, Dict, Tuple

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from backend.core.config import Settings
from backend.core.logging import request_id_ctx


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter keyed by scope + client identifier."""

    def __init__(self, window_seconds: int = 60) -> None:
        self.window_seconds = window_seconds
        self._buckets: Dict[Tuple[str, str], Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, scope: str, key: str, limit: int) -> Tuple[bool, int, int]:
        """Record request if under limit; return (allowed, remaining, retry_after_seconds)."""
        now = time.monotonic()
        cutoff = now - self.window_seconds
        bucket_key = (scope, key)

        with self._lock:
            bucket = self._buckets[bucket_key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= limit:
                retry_after = max(1, math.ceil(self.window_seconds - (now - bucket[0])))
                return False, 0, retry_after

            bucket.append(now)
            remaining = max(0, limit - len(bucket))
            return True, remaining, 0


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Apply per-IP sliding-window rate limits across auth, compute, and general API routes."""

    def __init__(self, app, settings: Settings) -> None:
        super().__init__(app)
        self.settings = settings
        self.limiter = SlidingWindowRateLimiter(window_seconds=60)

    def _classify_route(self, path: str, method: str) -> Tuple[str, int] | None:
        if method == "OPTIONS":
            return None
        prefix = self.settings.API_V1_PREFIX
        if path in {"/", f"{prefix}/health", f"{prefix}/health/ready"}:
            return None
        if path in {
            f"{prefix}/auth/login",
            f"{prefix}/auth/token",
            f"{prefix}/auth/register",
            f"{prefix}/auth/refresh",
        }:
            return "auth", self.settings.RATE_LIMIT_AUTH_PER_MINUTE
        if (
            path.startswith(f"{prefix}/ml/")
            or path == f"{prefix}/queries/analyze"
            or path == f"{prefix}/ingestion/netcdf"
            or path == f"{prefix}/profiles/export"
        ):
            return "compute", self.settings.RATE_LIMIT_COMPUTE_PER_MINUTE
        return "api", self.settings.RATE_LIMIT_API_PER_MINUTE

    def _client_key(self, request: Request) -> str:
        return request.client.host if request.client and request.client.host else "unknown"

    async def dispatch(self, request: Request, call_next):
        if not self.settings.RATE_LIMIT_ENABLED:
            return await call_next(request)

        classified = self._classify_route(request.url.path, request.method)
        if classified is None:
            return await call_next(request)

        scope, limit = classified
        client_id = self._client_key(request)
        allowed, remaining, retry_after = self.limiter.check(scope, client_id, limit)
        if not allowed:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": {
                        "code": "rate_limit_exceeded",
                        "message": "Too many requests. Please retry after the cooldown window.",
                        "details": {"scope": scope, "retry_after_seconds": retry_after},
                        "request_id": request_id_ctx.get("-"),
                    }
                },
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": "0",
                },
            )

        response: Response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach defensive HTTP security headers to every backend response."""

    def __init__(self, app, settings: Settings) -> None:
        super().__init__(app)
        self.settings = settings

    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"

        path = request.url.path
        if not path.startswith("/docs") and not path.startswith("/redoc"):
            response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"

        prefix = self.settings.API_V1_PREFIX
        if path.startswith(f"{prefix}/auth") or path == f"{prefix}/profiles/export":
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
            response.headers["Pragma"] = "no-cache"

        if self.settings.is_production:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

        return response

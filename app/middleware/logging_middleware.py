"""Trace ID and request/response logging middleware."""

import time
import uuid
from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.logging_config import trace_id_var, get_logger


def _http_logger():
    """Resolve logger at request time so tests can inject a capture logger."""
    return get_logger("http")


class TraceIdAndLoggingMiddleware(BaseHTTPMiddleware):
    """
    Assigns a unique trace_id to each request and logs request start/end with
    method, path, status, duration. trace_id is stored in context so all logs
    during the request include it.
    """

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        trace_id = request.headers.get("X-Trace-ID") or str(uuid.uuid4())
        token = trace_id_var.set(trace_id)
        start = time.perf_counter()
        try:
            _http_logger().info(
                "request_started",
                method=request.method,
                path=request.url.path,
                query=str(request.url.query) or None,
            )
            response = await call_next(request)
            duration_ms = (time.perf_counter() - start) * 1000
            _http_logger().info(
                "request_finished",
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                duration_ms=round(duration_ms, 2),
            )
            response.headers["X-Trace-ID"] = trace_id
            return response
        except Exception as exc:
            duration_ms = (time.perf_counter() - start) * 1000
            _http_logger().error(
                "request_failed",
                method=request.method,
                path=request.url.path,
                error=str(exc),
                duration_ms=round(duration_ms, 2),
                exc_info=True,
            )
            raise
        finally:
            trace_id_var.reset(token)

"""Integration tests: logging middleware, trace ID in response, request/response logged as JSON."""

import json
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.logging_config import configure_logging_for_test, configure_logging
from app.middleware.logging_middleware import TraceIdAndLoggingMiddleware


@pytest.fixture
async def app_with_logging_middleware(app: FastAPI) -> FastAPI:
    """Same as app but with TraceIdAndLoggingMiddleware so requests get trace_id and logs."""
    app.add_middleware(TraceIdAndLoggingMiddleware)
    return app


@pytest.mark.asyncio
async def test_response_includes_x_trace_id(app_with_logging_middleware: FastAPI):
    """Response must include X-Trace-ID header (server-generated or client-provided)."""
    async with AsyncClient(
        transport=ASGITransport(app=app_with_logging_middleware),
        base_url="http://test",
    ) as client:
        r = await client.get("/health")
    assert r.status_code == 200
    assert "X-Trace-ID" in r.headers
    assert len(r.headers["X-Trace-ID"]) > 0


@pytest.mark.asyncio
async def test_client_trace_id_echoed(app_with_logging_middleware: FastAPI):
    """When client sends X-Trace-ID, response echoes the same value."""
    async with AsyncClient(
        transport=ASGITransport(app=app_with_logging_middleware),
        base_url="http://test",
    ) as client:
        r = await client.get("/health", headers={"X-Trace-ID": "my-trace-123"})
    assert r.status_code == 200
    assert r.headers["X-Trace-ID"] == "my-trace-123"


@pytest.mark.asyncio
async def test_request_logged_as_json_with_trace_id(app_with_logging_middleware: FastAPI):
    """One request produces request_started and request_finished logs as JSON with trace_id and severity."""
    capture: list[str] = []
    configure_logging_for_test(capture)
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app_with_logging_middleware),
            base_url="http://test",
        ) as client:
            r = await client.get("/health", headers={"X-Trace-ID": "integration-trace-999"})
        assert r.status_code == 200

        # Find request_started and request_finished (there may be other logs)
        parsed = [json.loads(line) for line in capture]
        started = next((p for p in parsed if p.get("event") == "request_started"), None)
        finished = next((p for p in parsed if p.get("event") == "request_finished"), None)
        assert started is not None, f"expected request_started in {parsed}"
        assert finished is not None, f"expected request_finished in {parsed}"

        assert started["trace_id"] == "integration-trace-999"
        assert started["severity"] == "INFO"
        assert started["method"] == "GET"
        assert started["path"] == "/health"

        assert finished["trace_id"] == "integration-trace-999"
        assert finished["severity"] == "INFO"
        assert finished["status_code"] == 200
        assert "duration_ms" in finished
    finally:
        configure_logging(log_level="INFO", log_file=None)

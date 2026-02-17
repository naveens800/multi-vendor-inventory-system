"""Unit tests for logging: redaction, trace_id, severity, JSON output."""

import json
import pytest

from app.logging_config import (
    REDACT_PLACEHOLDER,
    redact_sensitive_processor,
    add_trace_id_processor,
    add_severity_processor,
    trace_id_var,
    configure_logging_for_test,
    configure_logging,
    get_logger,
)


class TestRedaction:
    """Sensitive keys and card-like patterns are redacted."""

    def test_redacts_password_key(self):
        event = {"event": "login", "user": "alice", "password": "secret123"}
        out = redact_sensitive_processor(None, "info", event.copy())
        assert out["password"] == REDACT_PLACEHOLDER
        assert out["user"] == "alice"

    def test_redacts_token_key(self):
        event = {"event": "auth", "token": "Bearer abc"}
        out = redact_sensitive_processor(None, "info", event.copy())
        assert out["token"] == REDACT_PLACEHOLDER

    def test_redacts_case_insensitive(self):
        event = {"event": "e", "PASSWORD": "x", "Api_Key": "y"}
        out = redact_sensitive_processor(None, "info", event.copy())
        assert out["PASSWORD"] == REDACT_PLACEHOLDER
        assert out["Api_Key"] == REDACT_PLACEHOLDER

    def test_redacts_card_like_string(self):
        event = {"event": "pay", "card": "4111111111111111"}
        out = redact_sensitive_processor(None, "info", event.copy())
        assert out["card"] == REDACT_PLACEHOLDER

    def test_redacts_nested_dict(self):
        event = {"event": "e", "payload": {"user": "a", "password": "p"}}
        out = redact_sensitive_processor(None, "info", event.copy())
        assert out["payload"]["password"] == REDACT_PLACEHOLDER
        assert out["payload"]["user"] == "a"

    def test_leaves_normal_keys_unchanged(self):
        event = {"event": "item_created", "item_id": 1, "sku": "X-1"}
        out = redact_sensitive_processor(None, "info", event.copy())
        assert out["item_id"] == 1
        assert out["sku"] == "X-1"


class TestTraceIdProcessor:
    """trace_id from context var is added to event dict."""

    def test_adds_trace_id_when_set(self):
        event = {"event": "test"}
        token = trace_id_var.set("trace-123")
        try:
            out = add_trace_id_processor(None, "info", event.copy())
            assert out["trace_id"] == "trace-123"
        finally:
            trace_id_var.reset(token)

    def test_no_trace_id_when_not_set(self):
        event = {"event": "test"}
        out = add_trace_id_processor(None, "info", event.copy())
        assert "trace_id" not in out


class TestSeverityProcessor:
    """Log method name maps to severity field."""

    def test_info_severity(self):
        event = {"event": "e"}
        out = add_severity_processor(None, "info", event.copy())
        assert out["severity"] == "INFO"

    def test_warning_severity(self):
        event = {"event": "e"}
        out = add_severity_processor(None, "warning", event.copy())
        assert out["severity"] == "WARNING"

    def test_error_severity(self):
        event = {"event": "e"}
        out = add_severity_processor(None, "error", event.copy())
        assert out["severity"] == "ERROR"

    def test_critical_severity(self):
        event = {"event": "e"}
        out = add_severity_processor(None, "critical", event.copy())
        assert out["severity"] == "CRITICAL"


class TestStructuredJsonOutput:
    """Full pipeline produces valid JSON with expected keys."""

    def test_capture_is_valid_json_with_severity_and_trace_id(self):
        capture: list[str] = []
        configure_logging_for_test(capture)
        try:
            token = trace_id_var.set("test-trace-456")
            try:
                log = get_logger("test")
                log.info("test_event", key="value")
            finally:
                trace_id_var.reset(token)
            assert len(capture) == 1
            parsed = json.loads(capture[0])
            assert parsed["event"] == "test_event"
            assert parsed["key"] == "value"
            assert parsed["severity"] == "INFO"
            assert parsed["trace_id"] == "test-trace-456"
            assert "timestamp" in parsed
        finally:
            configure_logging(log_level="INFO", log_file=None)

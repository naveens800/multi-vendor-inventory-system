"""
Structured logging: JSON output, severity levels, trace IDs, redaction, append-only file.

- Structured Format: JSON for search/filter/analysis.
- Severity Levels: INFO, WARNING, ERROR, CRITICAL.
- Rich Context: Trace ID per request (set in middleware).
- Security: Append-only file handler when log_file is set (tamper-resistant; full
  immutability depends on OS/audit system).
- Privacy: Redact known sensitive keys and card-number-like patterns.
"""

import logging
import re
import sys
from contextvars import ContextVar
from typing import Any

import structlog
from structlog.types import EventDict, Processor

# Trace ID for the current request; set by middleware.
trace_id_var: ContextVar[str | None] = ContextVar("trace_id", default=None)

# Keys whose values are always redacted (case-insensitive match).
REDACT_KEYS = frozenset({
    "password", "passwd", "pwd", "secret", "token", "api_key", "apikey",
    "authorization", "auth", "credit_card", "creditcard", "card_number",
    "cvv", "cvc", "ssn", "session_id", "cookie",
})
REDACT_PLACEHOLDER = "[REDACTED]"

# Luhn-valid-looking 13–19 digit sequences (optionally space/dash separated) redacted as card.
CARD_PATTERN = re.compile(
    r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13}|3(?:0[0-5]|[68][0-9])[0-9]{11}|6(?:011|5[0-9]{2})[0-9]{12}|(?:2131|1800|35[0-9]{3})[0-9]{11})\b"
    r"|(?:\d{4}[\s\-]?){3}\d{4}\b"
)


def _redact_value(key: str, value: Any) -> Any:
    """Redact value if key is sensitive or value looks like a card number."""
    if key and key.lower() in REDACT_KEYS:
        return REDACT_PLACEHOLDER
    if isinstance(value, str) and CARD_PATTERN.search(value):
        return REDACT_PLACEHOLDER
    if isinstance(value, dict):
        return {k: _redact_value(k, v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_redact_value("", v) for v in value]
    return value


def redact_sensitive_processor(_: Any, __: str, event_dict: EventDict) -> EventDict:
    """Structlog processor: redact sensitive keys and card-like strings in event_dict."""
    out: EventDict = {}
    for key, value in event_dict.items():
        out[key] = _redact_value(key, value)
    return out


def add_trace_id_processor(_: Any, __: str, event_dict: EventDict) -> EventDict:
    """Add trace_id from context var to every log event."""
    tid = trace_id_var.get()
    if tid is not None:
        event_dict["trace_id"] = tid
    return event_dict


def add_severity_processor(_: Any, method_name: str, event_dict: EventDict) -> EventDict:
    """Map structlog method to standard severity (INFO, WARNING, ERROR, CRITICAL)."""
    severity = "INFO"
    if method_name == "warning":
        severity = "WARNING"
    elif method_name == "error":
        severity = "ERROR"
    elif method_name == "critical" or method_name == "fatal":
        severity = "CRITICAL"
    elif method_name == "debug":
        severity = "DEBUG"
    event_dict["severity"] = severity
    return event_dict


class _MultiStreamLogger:
    """Writes the same log line to multiple streams (stdout + optional append-only file)."""

    def __init__(self, streams: list[Any]) -> None:
        self._streams = streams

    def msg(self, message: str) -> None:
        for s in self._streams:
            try:
                if hasattr(s, "write"):
                    s.write(message + "\n")
                    if hasattr(s, "flush"):
                        s.flush()
            except OSError:
                pass


def configure_logging(
    *,
    log_level: str = "INFO",
    log_file: str | None = None,
) -> None:
    """
    Configure structlog for JSON output, severity, trace_id, and redaction.
    If log_file is set, logs are also written append-only to that path (tamper-resistant).
    """
    level = getattr(logging, log_level.upper(), logging.INFO)
    shared_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        add_trace_id_processor,
        structlog.processors.add_log_level,
        add_severity_processor,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        redact_sensitive_processor,
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer(),
    ]

    streams: list[Any] = [sys.stdout]
    if log_file:
        try:
            streams.append(open(log_file, "a", encoding="utf-8"))  # noqa: SIM115
        except OSError:
            pass

    logger_factory: Any
    if len(streams) > 1:
        multi = _MultiStreamLogger(streams)
        logger_factory = lambda *args, **kwargs: multi  # noqa: E731
    else:
        logger_factory = structlog.PrintLoggerFactory(file=sys.stdout)

    structlog.configure(
        processors=shared_processors,
        wrapper_class=structlog.make_filtering_bound_logger(level),
        context_class=dict,
        logger_factory=logger_factory,
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.BoundLogger:
    """Return a bound logger for the given module (use after configure_logging)."""
    return structlog.get_logger(name)


def configure_logging_for_test(capture_list: list[str]) -> None:
    """
    Configure structlog to append JSON lines to capture_list (for tests).
    Uses the same processors (trace_id, severity, redaction) but no cache so
    loggers pick up this config when created.
    """
    import logging
    level = logging.INFO
    shared_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        add_trace_id_processor,
        structlog.processors.add_log_level,
        add_severity_processor,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        redact_sensitive_processor,
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer(),
    ]

    class ListCapture:
        """Logger that appends rendered messages to a list; supports .info(), .warning(), etc."""

        def __init__(self, out: list[str]) -> None:
            self._out = out

        def msg(self, message: str) -> None:
            self._out.append(message)

        def info(self, message: str) -> None:
            self._out.append(message)

        def warning(self, message: str) -> None:
            self._out.append(message)

        def error(self, message: str) -> None:
            self._out.append(message)

        def debug(self, message: str) -> None:
            self._out.append(message)

        def critical(self, message: str) -> None:
            self._out.append(message)

    structlog.configure(
        processors=shared_processors,
        wrapper_class=structlog.make_filtering_bound_logger(level),
        context_class=dict,
        logger_factory=lambda *args, **kwargs: ListCapture(capture_list),
        cache_logger_on_first_use=False,
    )

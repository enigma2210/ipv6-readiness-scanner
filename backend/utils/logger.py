import json
import logging
from datetime import datetime, timezone
from typing import Any

LOG_EXTRA_FIELDS_KEY = "extra_fields"


class JsonLogFormatter(logging.Formatter):
    """Format log records as single-line JSON payloads."""

    def format(self, record: logging.LogRecord) -> str:
        """Serialize a log record.

        Args:
            record: Log record to format.

        Returns:
            JSON string with timestamp, level, logger name, message, and extras.
        """
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        extra_fields = getattr(record, LOG_EXTRA_FIELDS_KEY, None)
        if isinstance(extra_fields, dict):
            payload.update(extra_fields)

        return json.dumps(payload, ensure_ascii=True)


def get_logger(name: str = "ipv6_dns_analyzer", level: int = logging.INFO) -> logging.Logger:
    """Get or create a configured JSON logger.

    Args:
        name: Logger name.
        level: Logging level.

    Returns:
        Configured logger instance.

    Edge Cases:
        Reuses existing handlers to avoid duplicate logs.
    """
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(level)
    handler = logging.StreamHandler()
    handler.setFormatter(JsonLogFormatter())
    logger.addHandler(handler)
    logger.propagate = False
    return logger


def log_event(logger: logging.Logger, level: int, message: str, **kwargs: Any) -> None:
    """Log a structured event with metadata fields.

    Args:
        logger: Target logger.
        level: Logging severity.
        message: Event message name.
        **kwargs: Structured event attributes.
    """
    logger.log(level, message, extra={LOG_EXTRA_FIELDS_KEY: kwargs})

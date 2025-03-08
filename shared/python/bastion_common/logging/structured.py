"""Structured JSON logging configuration for all Bastion services.

Provides consistent, machine-parseable log output across all microservices.
Every log entry includes: timestamp, level, service name, correlation ID,
and event-specific data.

Usage:
    from bastion_common.logging import configure_logging, get_logger

    configure_logging(service_name="market-data", log_level="INFO")
    logger = get_logger(__name__)
    logger.info("price_fetched", symbol="AAPL", price=150.25)
"""

from __future__ import annotations

import logging
import sys
from typing import Any

import structlog


def configure_logging(
    service_name: str,
    log_level: str = "INFO",
    json_output: bool = True,
) -> None:
    """Configure structured logging for a Bastion service.

    Args:
        service_name: Name of the service (e.g., "market-data", "portfolio").
        log_level: Minimum log level (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        json_output: If True, output JSON. If False, output human-readable (dev mode).
    """
    shared_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        _add_service_name(service_name),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    if json_output:
        renderer: structlog.types.Processor = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer(colors=True)

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.processors.UnicodeDecoder(),
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, log_level.upper(), logging.INFO)
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Get a structured logger instance.

    Args:
        name: Logger name, typically __name__ of the calling module.

    Returns:
        A bound structlog logger.
    """
    return structlog.get_logger(name)  # type: ignore[return-value]


def _add_service_name(service_name: str) -> structlog.types.Processor:
    """Create a processor that adds the service name to every log entry."""

    def processor(
        logger: Any,
        method_name: str,
        event_dict: structlog.types.EventDict,
    ) -> structlog.types.EventDict:
        event_dict["service"] = service_name
        return event_dict

    return processor

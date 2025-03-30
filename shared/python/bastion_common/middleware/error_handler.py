"""Global exception handler for consistent error responses.

Ensures all unhandled exceptions return a standardized JSON error
response instead of leaking stack traces to clients.
"""

from __future__ import annotations

import structlog
from fastapi import Request
from fastapi.responses import JSONResponse

logger = structlog.get_logger(__name__)


class ServiceError(Exception):
    """Base exception for all Bastion service errors."""

    def __init__(
        self,
        message: str,
        status_code: int = 500,
        error_code: str = "INTERNAL_ERROR",
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(message)


class NotFoundError(ServiceError):
    """Resource not found."""

    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(message, status_code=404, error_code="NOT_FOUND")


class ValidationError(ServiceError):
    """Invalid input data."""

    def __init__(self, message: str = "Invalid input") -> None:
        super().__init__(message, status_code=422, error_code="VALIDATION_ERROR")


class AuthenticationError(ServiceError):
    """Authentication failed."""

    def __init__(self, message: str = "Authentication required") -> None:
        super().__init__(message, status_code=401, error_code="AUTHENTICATION_ERROR")


class AuthorizationError(ServiceError):
    """Insufficient permissions."""

    def __init__(self, message: str = "Insufficient permissions") -> None:
        super().__init__(message, status_code=403, error_code="AUTHORIZATION_ERROR")


async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle all unhandled exceptions with a consistent JSON response.

    ServiceError subclasses return their specific status codes and messages.
    All other exceptions return a generic 500 error to avoid leaking internals.
    """
    if isinstance(exc, ServiceError):
        logger.warning(
            "service_error",
            error_code=exc.error_code,
            status_code=exc.status_code,
            message=exc.message,
            path=str(request.url.path),
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.error_code,
                    "message": exc.message,
                }
            },
        )

    logger.exception(
        "unhandled_exception",
        exc_type=type(exc).__name__,
        path=str(request.url.path),
        method=request.method,
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred",
            }
        },
    )

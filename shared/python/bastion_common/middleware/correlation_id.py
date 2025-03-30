"""Correlation ID middleware for request tracing across services.

Every incoming request is assigned a unique correlation ID (or reuses
one from the X-Correlation-ID header). This ID propagates through all
inter-service calls and appears in every log entry, enabling end-to-end
request tracing across the distributed system.
"""

from __future__ import annotations

from uuid import uuid4

import structlog
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

CORRELATION_ID_HEADER = "X-Correlation-ID"


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """Middleware that ensures every request has a correlation ID.

    If the incoming request has an X-Correlation-ID header, it is reused.
    Otherwise, a new UUID is generated. The correlation ID is:
    1. Bound to structlog context vars for all log entries in this request
    2. Added to the response headers for client-side tracing
    """

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        correlation_id = request.headers.get(CORRELATION_ID_HEADER, str(uuid4()))

        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(correlation_id=correlation_id)

        response = await call_next(request)
        response.headers[CORRELATION_ID_HEADER] = correlation_id

        return response

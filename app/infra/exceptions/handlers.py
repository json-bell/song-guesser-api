import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .errors import DomainError

logger = logging.getLogger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    """Every error the API writes is `{"detail": …, "code": …}`. FastAPI's own request
    validation errors (e.g. an out-of-range threshold) keep their standard 422 shape."""

    @app.exception_handler(DomainError)
    async def domain_error_handler(request: Request, exc: DomainError):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": str(exc), "code": exc.code},
        )

    @app.exception_handler(Exception)
    async def unexpected_error_handler(request: Request, exc: Exception):
        # A bug, not a reported error: log it, and don't leak its message to the client.
        logger.exception("Unhandled error on %s", request.url.path)
        return JSONResponse(
            status_code=500,
            content={"detail": "Something went wrong.", "code": "internal_error"},
        )

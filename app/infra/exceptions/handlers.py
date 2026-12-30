import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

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


class UnexpectedErrorMiddleware:
    """Turns a bug into `500 internal_error`. FastAPI's own catch-all runs outside the CORS
    middleware, so browsers can't read its responses. Add this before that middleware."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        has_started = False

        async def send_and_note(message: Message) -> None:
            nonlocal has_started
            has_started = True
            await send(message)

        try:
            await self.app(scope, receive, send_and_note)
        except Exception:
            if has_started:
                raise
            # Log it, and don't leak its message to the client.
            logger.exception("Unhandled error on %s", scope["path"])
            response = JSONResponse(
                status_code=500,
                content={"detail": "Something went wrong.", "code": "internal_error"},
            )
            await response(scope, receive, send)

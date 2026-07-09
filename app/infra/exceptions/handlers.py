from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from .errors import SongNotFoundError


def register_exception_handlers(app: FastAPI) -> None:
    """Registers all global exception handlers to the FastAPI app."""

    @app.exception_handler(SongNotFoundError)
    async def song_not_found_handler(request: Request, exc: SongNotFoundError):
        return JSONResponse(
            status_code=404,
            content={"detail": str(exc)},
        )

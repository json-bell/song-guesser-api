from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.features.game.router import router as game_router
from app.features.health.router import router as health_router
from app.features.songs.router import router as songs_router


from app.infra.exceptions.handlers import (
    UnexpectedErrorMiddleware,
    register_exception_handlers,
)
from app.infra.settings import settings


def create_application() -> FastAPI:

    # Guesses read precomputed vectors from the database: the fastText model is only
    # loaded by the seeding scripts, never by the API.
    app = FastAPI(title="Song Guesser API")

    # The last one added runs first, so CORS headers reach these errors too.
    app.add_middleware(UnexpectedErrorMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    app.include_router(game_router)
    app.include_router(health_router)
    app.include_router(songs_router)

    return app


app = create_application()

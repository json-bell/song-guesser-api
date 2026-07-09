from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.language.embedder import FastTextEmbedder, EmbedService


from app.features.game.router import router as game_router
from app.features.health.router import router as health_router


from app.infra.exceptions.handlers import register_exception_handlers


def create_application() -> FastAPI:

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        embedder = FastTextEmbedder()
        app.state.embed_service = EmbedService(embedder)

        yield

    app = FastAPI(lifespan=lifespan, title="Song Guesser API")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    app.include_router(game_router)
    app.include_router(health_router)

    return app


app = create_application()

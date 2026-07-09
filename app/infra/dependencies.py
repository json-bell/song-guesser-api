from fastapi import Request

from collections.abc import Generator

from app.language.embedder import EmbedService
from app.infra.db import SessionLocal


def get_embed_service(request: Request) -> EmbedService:
    return request.app.state.embed_service


def get_db() -> Generator:

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()

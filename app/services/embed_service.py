# app/services/embed_service.py

from app.core.embedder import FastTextEmbedder


class EmbedService:
    def __init__(self, embedder: FastTextEmbedder) -> None:
        self._embedder = embedder

    def embed_text(self, text: str) -> list[float]:
        # business logic lives here (preprocessing, validation, etc.)
        cleaned = text.strip().lower()
        return self._embedder.embed(cleaned)

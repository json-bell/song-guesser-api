from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, Request

from app.core.embedder import FastTextEmbedder
from app.services.embed_service import EmbedService
from app.services.similarity import SimilarityCalculator

from app.services.tokens import LyricConverter


MODEL_PATH = "models/cc.en.300.bin"


@asynccontextmanager
async def lifespan(app: FastAPI):
    embedder = FastTextEmbedder(MODEL_PATH)
    app.state.embed_service = EmbedService(embedder)

    yield

    # cleanup (optional)
    pass


app = FastAPI(lifespan=lifespan)


# ---- dependency ----
def get_embed_service(request: Request) -> EmbedService:
    return request.app.state.embed_service


@app.get("/embed")
def embed(text: str, service: EmbedService = Depends(get_embed_service)):
    return {"vector": service.embed_text(text)}


@app.get("/similarity")
def similarity(a: str, b: str, service: EmbedService = Depends(get_embed_service)):
    embededA = service.embed_text(a)
    embededB = service.embed_text(b)
    return {"similarity": SimilarityCalculator.cosine_similarity(embededA, embededB)}


@app.get("/tokens")
def tokens(songId: int, service: EmbedService = Depends(get_embed_service)):
    tokens = LyricConverter(service).song_id_to_tokens(songId)
    return {"tokens": tokens}

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.language.embedder import EmbedService

from app.infra.dependencies import get_db, get_embed_service


router = APIRouter(
    prefix="/health",
    tags=["Game"],
)


@router.get("/")
def api_health():
    return {"msg": "success"}


@router.get("/db")
def db_health(db: Session = Depends(get_db)):

    result = db.execute(text("SELECT 1"))

    return {"database": result.scalar()}


@router.get("/embedder")
def embedder_health(
    embed_service: EmbedService = Depends(get_embed_service),
):
    test_text = "health"

    try:
        embedding = embed_service.embed_text(test_text)

        return {
            "status": "ok",
            "embedding_dim": len(embedding),
            "model": embed_service.model_name,
        }

    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"Embedder unavailable: {str(e)}",
        )

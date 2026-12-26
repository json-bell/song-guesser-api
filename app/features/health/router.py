from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.infra.dependencies import get_db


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


@router.get("/vocabulary")
def vocabulary_health(db: Session = Depends(get_db)):
    """How many words the vocabulary holds, and how many have a vector. They should match
    after seeding; a gap means `make embed-words` didn't finish."""
    counts = (
        db.execute(
            text(
                """
                SELECT
                    (SELECT count(*) FROM vocabulary_words) AS words,
                    (SELECT count(*) FROM word_embeddings) AS embedded
                """
            )
        )
        .mappings()
        .one()
    )
    return {"words": counts["words"], "embedded": counts["embedded"]}

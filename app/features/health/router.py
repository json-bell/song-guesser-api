from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.infra.dependencies import get_db

from . import schemas, service

router = APIRouter(
    prefix="/health",
    tags=["Game"],
)


@router.get("/")
def api_health():
    return {"msg": "success"}


@router.get("/db")
def db_health(db: Session = Depends(get_db, scope="function")):

    result = db.execute(text("SELECT 1"))

    return {"database": result.scalar()}


@router.get("/vocabulary", response_model=schemas.VocabularyHealthResponse)
def vocabulary_health(db: Session = Depends(get_db, scope="function")):
    """How many words the vocabulary holds, how many have a vector, and the first words
    without one. `missing` is empty when healthy; otherwise run `make embed-words`."""
    return service.check_vocabulary(db)

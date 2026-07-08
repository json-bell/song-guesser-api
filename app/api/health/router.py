from fastapi import (
    APIRouter,
    Depends,
)
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.dependencies import get_db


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

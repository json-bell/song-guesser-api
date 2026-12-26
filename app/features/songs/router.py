from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.infra.dependencies import get_db

from . import schemas, service

router = APIRouter(
    prefix="/songs",
    tags=["Songs"],
)


@router.get("/random", response_model=schemas.RandomSongResponse)
def random_song(response: Response, db: Session = Depends(get_db)):
    # Different on every call, so no browser or CDN may reuse an earlier answer.
    response.headers["Cache-Control"] = "no-store"
    return service.pick_random_song(db)

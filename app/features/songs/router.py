from datetime import datetime

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.infra.dependencies import current_time, get_db

from . import schemas, service
from .daily import daily_song_id

router = APIRouter(
    prefix="/songs",
    tags=["Songs"],
)


@router.get("/random", response_model=schemas.RandomSongResponse)
def random_song(response: Response, db: Session = Depends(get_db, scope="function")):
    # Different on every call, so no browser or CDN may reuse an earlier answer.
    response.headers["Cache-Control"] = "no-store"
    return service.pick_random_song(db)


@router.get("/daily", response_model=schemas.DailySongResponse)
def daily_song(response: Response, now: datetime = Depends(current_time)):
    # An answer reused after midnight would be yesterday's song.
    response.headers["Cache-Control"] = "no-store"
    today = now.date()
    return schemas.DailySongResponse(song_id=daily_song_id(today), date=today)

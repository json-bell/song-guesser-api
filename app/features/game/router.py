from fastapi import (
    APIRouter,
    Depends,
)

from sqlalchemy.orm import Session

from app.infra.dependencies import get_db, get_embed_service

from . import schemas, service

DEFAULT_MATCH_THRESHOLD = 0.60
DEFAULT_REVEAL_THRESHOLD = 1


router = APIRouter(
    prefix="/game",
    tags=["Game"],
)


@router.get(
    "/start/{song_id}",
    response_model=schemas.GameStartResponse,
)
def start_game(
    song_id: int,
    db: Session = Depends(get_db),
):
    return service.get_song_structure(
        db,
        song_id,
    )


@router.get(
    "/guess/{song_id}",
    response_model=schemas.GuessResponse,
)
def submit_guess(
    song_id: int,
    guess: str,
    threshold: float = DEFAULT_MATCH_THRESHOLD,
    db: Session = Depends(get_db),
    embed_service=Depends(get_embed_service),
):

    return service.calculate_word_similarity(
        db=db,
        song_id=song_id,
        guess=guess,
        embed_service=embed_service,
        MATCH_THRESHOLD=threshold,
        REVEAL_THRESHOLD=DEFAULT_REVEAL_THRESHOLD,
    )

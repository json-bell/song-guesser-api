from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    Query,
)

from sqlalchemy.orm import Session

from app.infra.dependencies import get_db

from . import schemas, service

Threshold = Annotated[float, Query(ge=0, le=1)]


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
    db: Session = Depends(get_db, scope="function"),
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
    threshold: Threshold = schemas.DEFAULT_MATCH_THRESHOLD,
    reveal_threshold: Threshold = schemas.DEFAULT_REVEAL_THRESHOLD,
    title_threshold: Threshold = schemas.DEFAULT_MATCH_THRESHOLD,
    title_reveal_threshold: Threshold = schemas.DEFAULT_REVEAL_THRESHOLD,
    db: Session = Depends(get_db, scope="function"),
):

    return service.calculate_word_similarity(
        db=db,
        song_id=song_id,
        guess=guess,
        thresholds=section_thresholds(
            threshold, reveal_threshold, title_threshold, title_reveal_threshold
        ),
    )


@router.post(
    "/guesses/{song_id}",
    response_model=schemas.GuessesResponse,
)
def submit_guesses(
    song_id: int,
    request: schemas.GuessesRequest,
    db: Session = Depends(get_db, scope="function"),
):
    return service.score_guesses(
        db=db,
        song_id=song_id,
        guesses=request.guesses,
        thresholds=section_thresholds(
            request.threshold,
            request.reveal_threshold,
            request.title_threshold,
            request.title_reveal_threshold,
        ),
    )


def section_thresholds(
    match: float, reveal: float, title_match: float, title_reveal: float
) -> dict[str, schemas.Thresholds]:
    return {
        "lyrics": schemas.Thresholds(match=match, reveal=reveal),
        "title": schemas.Thresholds(match=title_match, reveal=title_reveal),
    }

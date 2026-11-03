from sqlalchemy import text
from sqlalchemy.orm import Session

from .schemas import (
    GameStartResponse,
    LayoutToken,
    GuessResponse,
    SimilarityMatch,
    Reveal,
)

from app.language.embedder import EmbedService
from app.language.words import normalise

from app.language.similarity import cosine_similarity

from app.infra.exceptions.errors import SongNotFoundError


def get_song_structure(
    db: Session,
    song_id: int,
):  # -> GameStartResponse:

    song = (
        db.execute(
            text(
                """
            SELECT
                id
            FROM songs
            WHERE id = :song_id
            """
            ),
            {
                "song_id": song_id,
            },
        )
        .mappings()
        .first()
    )

    if not song:
        raise SongNotFoundError(song_id)

    rows = db.execute(
        text(
            """
            SELECT
                id,
                section,
                token_type,
                raw_text,
                word_length

            FROM song_tokens

            WHERE song_id = :song_id

            ORDER BY section, token_index
            """
        ),
        {
            "song_id": song_id,
        },
    ).mappings()

    tokens: dict[str, list[LayoutToken]] = {"title": [], "lyrics": []}

    for row in rows:
        if row["token_type"] == "word":
            tokens[row["section"]].append(
                LayoutToken(
                    token_id=row["id"],
                    token_type="word",
                    length=row["word_length"],
                )
            )

        else:
            tokens[row["section"]].append(
                LayoutToken(
                    token_id=row["id"],
                    token_type=row["token_type"],
                    content=row["raw_text"],
                )
            )

    return GameStartResponse(
        song_id=song["id"],
        title_tokens=tokens["title"],
        tokens=tokens["lyrics"],
    )


def calculate_word_similarity(
    db: Session,
    song_id: int,
    guess: str,
    embed_service: EmbedService,
    MATCH_THRESHOLD: float,
    REVEAL_THRESHOLD: float,
) -> GuessResponse:

    normalised_guess = normalise(guess)

    guess_embedding = embed_service.embed_text(normalised_guess)

    rows = db.execute(
        text(
            """
            SELECT
                song_tokens.id AS token_id,
                vocabulary_words.embedding,
                song_tokens.raw_text,
                vocabulary_words.normalised_word

            FROM song_tokens

            JOIN vocabulary_words
                ON vocabulary_words.id = song_tokens.vocabulary_word_id

            WHERE
                song_tokens.song_id = :song_id
                AND song_tokens.token_type = 'word'
            """
        ),
        {
            "song_id": song_id,
        },
    ).mappings()

    similarities = []
    reveals = []

    for row in rows:
        if normalised_guess == row["normalised_word"]:
            reveals.append(
                Reveal(
                    token_id=row["token_id"],
                    content=row["raw_text"],
                )
            )
            continue

        similarity = cosine_similarity(
            guess_embedding,
            row["embedding"],
        )

        if similarity < MATCH_THRESHOLD:
            continue

        if similarity >= REVEAL_THRESHOLD:
            reveals.append(
                Reveal(
                    token_id=row["token_id"],
                    content=row["raw_text"],
                )
            )
            continue

        similarities.append(
            SimilarityMatch(
                token_id=row["token_id"],
                similarity=similarity,
            )
        )

    return GuessResponse(
        guess=normalised_guess,
        similarities=similarities,
        reveals=reveals,
    )

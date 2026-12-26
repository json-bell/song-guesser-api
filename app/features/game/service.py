from sqlalchemy import text
from sqlalchemy.orm import Session

from .schemas import (
    GameStartResponse,
    LayoutToken,
    GuessResponse,
    SimilarityMatch,
    Reveal,
    Thresholds,
)

from app.language.words import clean_guess, is_valid_guess_piece, normalise

from app.language.similarity import cosine_similarity

from app.infra.exceptions.errors import (
    InvalidGuessError,
    MissingEmbeddingError,
    SongNotFoundError,
)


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
    thresholds: dict[str, Thresholds],
) -> GuessResponse:

    cleaned_guess = clean_guess(guess)
    if not is_valid_guess_piece(cleaned_guess):
        raise InvalidGuessError(guess)
    normalised_guess = normalise(cleaned_guess)
    # A bare ending fills the gap after a shown apostrophe: `t` also reveals `'t`.
    matching_words = {normalised_guess, "'" + normalised_guess}

    guess_word = (
        db.execute(
            text(
                """
                SELECT word_embeddings.embedding
                FROM vocabulary_words
                LEFT JOIN word_embeddings
                    ON word_embeddings.vocabulary_word_id = vocabulary_words.id
                WHERE vocabulary_words.normalised = :guess
                """
            ),
            {"guess": normalised_guess},
        )
        .mappings()
        .first()
    )
    if guess_word is None:
        # Not in the vocabulary. 015 turns this into a `422 unknown_word`.
        return GuessResponse(guess=normalised_guess, similarities=[], reveals=[])
    if guess_word["embedding"] is None:
        raise MissingEmbeddingError(normalised_guess)
    guess_embedding = guess_word["embedding"]

    rows = db.execute(
        text(
            """
            SELECT
                song_tokens.id AS token_id,
                song_tokens.section,
                word_embeddings.embedding,
                song_tokens.raw_text,
                vocabulary_words.normalised

            FROM song_tokens

            JOIN vocabulary_words
                ON vocabulary_words.id = song_tokens.vocabulary_word_id

            JOIN word_embeddings
                ON word_embeddings.vocabulary_word_id = vocabulary_words.id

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
        if row["normalised"] in matching_words:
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
        section_thresholds = thresholds[row["section"]]

        if similarity >= section_thresholds.reveal:
            reveals.append(
                Reveal(
                    token_id=row["token_id"],
                    content=row["raw_text"],
                )
            )
            continue

        if similarity < section_thresholds.match:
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

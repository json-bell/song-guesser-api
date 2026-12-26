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
    """Score a guess against a song's words. Three small queries, each with one job; the
    similarity is computed in Postgres, so no vector ever comes back to Python."""

    cleaned_guess = clean_guess(guess)
    if not is_valid_guess_piece(cleaned_guess):
        raise InvalidGuessError(guess)
    normalised_guess = normalise(cleaned_guess)

    guess_word_id = find_guess_word(db, normalised_guess)
    if guess_word_id is None:
        # Not in the vocabulary. 015 turns this into a `422 unknown_word`.
        return GuessResponse(guess=normalised_guess, similarities=[], reveals=[])

    close_tokens = find_close_tokens(db, song_id, guess_word_id, thresholds)
    # A bare ending fills the gap after a shown apostrophe: `t` also reveals `'t`.
    matching_tokens = find_matching_tokens(
        db, song_id, [normalised_guess, "'" + normalised_guess]
    )

    # A word match always reveals; otherwise the section's thresholds decide.
    reveals: dict[int, str] = dict(matching_tokens)
    similarities: dict[int, float] = {}
    for token_id, section, raw_text, similarity in close_tokens:
        if token_id in reveals:
            continue
        if similarity >= thresholds[section].reveal:
            reveals[token_id] = raw_text
        elif similarity >= thresholds[section].match:
            similarities[token_id] = similarity

    return GuessResponse(
        guess=normalised_guess,
        similarities=[
            SimilarityMatch(token_id=token_id, similarity=similarities[token_id])
            for token_id in sorted(similarities)
        ],
        reveals=[
            Reveal(token_id=token_id, content=reveals[token_id])
            for token_id in sorted(reveals)
        ],
    )


def find_guess_word(db: Session, normalised_guess: str) -> int | None:
    """The guess's vocabulary word id, or None if it isn't in the vocabulary. Raises if the
    word has no vector (an unfinished seed). Checks for the vector without fetching it."""
    row = (
        db.execute(
            text(
                """
                SELECT
                    vocabulary_words.id,
                    word_embeddings.vocabulary_word_id IS NOT NULL AS has_embedding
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
    if row is None:
        return None
    if not row["has_embedding"]:
        raise MissingEmbeddingError(normalised_guess)
    return row["id"]


def find_close_tokens(
    db: Session,
    song_id: int,
    guess_word_id: int,
    thresholds: dict[str, Thresholds],
) -> list[tuple[int, str, str, float]]:
    """The song's word tokens whose similarity to the guess reaches their section's lower
    threshold, as (token id, section, displayed text, similarity). Only these rows leave
    the database, never the vectors."""
    rows = db.execute(
        text(
            """
            SELECT
                song_tokens.id AS token_id,
                song_tokens.section,
                song_tokens.raw_text,
                1 - (word_embeddings.embedding <=> guess.embedding) AS similarity
            FROM song_tokens
            JOIN word_embeddings
                ON word_embeddings.vocabulary_word_id = song_tokens.vocabulary_word_id
            CROSS JOIN (
                SELECT embedding
                FROM word_embeddings
                WHERE vocabulary_word_id = :guess_word_id
            ) AS guess
            WHERE
                song_tokens.song_id = :song_id
                AND song_tokens.token_type = 'word'
                AND 1 - (word_embeddings.embedding <=> guess.embedding) >= CASE
                    WHEN song_tokens.section = 'title' THEN :title_floor
                    ELSE :lyrics_floor
                END
            """
        ),
        {
            "song_id": song_id,
            "guess_word_id": guess_word_id,
            "title_floor": lowest_threshold(thresholds["title"]),
            "lyrics_floor": lowest_threshold(thresholds["lyrics"]),
        },
    ).mappings()
    return [
        (row["token_id"], row["section"], row["raw_text"], float(row["similarity"]))
        for row in rows
    ]


def lowest_threshold(section_thresholds: Thresholds) -> float:
    # A reveal threshold below the hint threshold still reveals, so filter by the lower.
    return min(section_thresholds.match, section_thresholds.reveal)


def find_matching_tokens(
    db: Session, song_id: int, keys: list[str]
) -> list[tuple[int, str]]:
    """The song's word tokens whose word is one of these keys, as (token id, text)."""
    rows = db.execute(
        text(
            """
            SELECT song_tokens.id AS token_id, song_tokens.raw_text
            FROM song_tokens
            JOIN vocabulary_words
                ON vocabulary_words.id = song_tokens.vocabulary_word_id
            WHERE
                song_tokens.song_id = :song_id
                AND vocabulary_words.normalised = ANY(:keys)
            """
        ),
        {"song_id": song_id, "keys": keys},
    ).mappings()
    return [(row["token_id"], row["raw_text"]) for row in rows]

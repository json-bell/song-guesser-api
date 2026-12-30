from typing import NamedTuple

from sqlalchemy import text
from sqlalchemy.orm import Session

from .schemas import (
    FailedGuess,
    GameStartResponse,
    GuessError,
    GuessesResponse,
    LayoutToken,
    GuessResponse,
    SimilarityMatch,
    Reveal,
    Thresholds,
)

from app.language.words import clean_guess, is_valid_guess_piece, normalise

from app.infra.exceptions.errors import (
    DomainError,
    InvalidGuessError,
    MissingEmbeddingError,
    SongNotFoundError,
    UnknownWordError,
)


def get_song_structure(
    db: Session,
    song_id: int,
):  # -> GameStartResponse:

    ensure_song_exists(db, song_id)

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
        song_id=song_id,
        title_tokens=tokens["title"],
        tokens=tokens["lyrics"],
    )


def ensure_song_exists(db: Session, song_id: int) -> None:
    exists = db.execute(
        text("SELECT EXISTS (SELECT 1 FROM songs WHERE id = :song_id)"),
        {"song_id": song_id},
    ).scalar_one()
    if not exists:
        raise SongNotFoundError(song_id)


def calculate_word_similarity(
    db: Session,
    song_id: int,
    guess: str,
    thresholds: dict[str, Thresholds],
) -> GuessResponse:
    """Score one guess against a song's words."""
    key = to_guess_key(guess)
    ensure_song_exists(db, song_id)
    result = score_keys(db, song_id, [key], thresholds)[key]
    if isinstance(result, DomainError):
        raise result
    return result


def score_guesses(
    db: Session,
    song_id: int,
    guesses: list[str],
    thresholds: dict[str, Thresholds],
) -> GuessesResponse:
    """Score several guesses, each as if it were sent alone. One that can't be scored gets
    its own error and doesn't affect the rest."""
    ensure_song_exists(db, song_id)

    keys: dict[str, str] = {}
    invalid: dict[str, DomainError] = {}
    for guess in guesses:
        try:
            keys[guess] = to_guess_key(guess)
        except InvalidGuessError as error:
            invalid[guess] = error
    scored = score_keys(db, song_id, list(set(keys.values())), thresholds)

    results: list[GuessResponse | FailedGuess] = []
    for guess in guesses:
        # An invalid guess has no normalised form, so it's echoed as sent.
        key = keys.get(guess, guess)
        result = invalid.get(guess) or scored[key]
        if isinstance(result, DomainError):
            reason = GuessError(detail=str(result), code=result.code)
            results.append(FailedGuess(guess=key, error=reason))
        else:
            results.append(result)
    return GuessesResponse(results=results)


def to_guess_key(guess: str) -> str:
    cleaned_guess = clean_guess(guess)
    if not is_valid_guess_piece(cleaned_guess):
        raise InvalidGuessError(guess)
    return normalise(cleaned_guess)


def score_keys(
    db: Session,
    song_id: int,
    keys: list[str],
    thresholds: dict[str, Thresholds],
) -> dict[str, GuessResponse | DomainError]:
    """Score normalised guesses, each giving a response or the reason it has none. Three
    queries however many there are; the similarity is computed in Postgres, so no vector ever
    comes back to Python."""
    results: dict[str, GuessResponse | DomainError] = {}

    words = find_guess_words(db, keys)
    key_by_word_id: dict[int, str] = {}
    for key in keys:
        if key not in words:
            results[key] = UnknownWordError(key)
        elif not words[key].has_embedding:
            results[key] = MissingEmbeddingError(key)
        else:
            key_by_word_id[words[key].id] = key

    # A word match always reveals; otherwise the section's thresholds decide.
    reveals: dict[str, dict[int, str]] = {key: {} for key in key_by_word_id.values()}
    similarities: dict[str, dict[int, float]] = {key: {} for key in reveals}

    # A bare ending fills the gap after a shown apostrophe: `t` also reveals `'t`.
    lyric_keys = [lyric_key for key in reveals for lyric_key in (key, "'" + key)]
    for lyric_key, token_id, raw_text in find_matching_tokens(db, song_id, lyric_keys):
        for key in (lyric_key, lyric_key.removeprefix("'")):
            if key in reveals:
                reveals[key][token_id] = raw_text

    for word_id, token_id, section, raw_text, similarity in find_close_tokens(
        db, song_id, list(key_by_word_id), thresholds
    ):
        key = key_by_word_id[word_id]
        if token_id in reveals[key]:
            continue
        if similarity >= thresholds[section].reveal:
            reveals[key][token_id] = raw_text
        elif similarity >= thresholds[section].match:
            similarities[key][token_id] = similarity

    for key in reveals:
        results[key] = GuessResponse(
            guess=key,
            similarities=[
                SimilarityMatch(token_id=token_id, similarity=similarity)
                for token_id, similarity in sorted(similarities[key].items())
            ],
            reveals=[
                Reveal(token_id=token_id, content=content)
                for token_id, content in sorted(reveals[key].items())
            ],
        )
    return results


class GuessWord(NamedTuple):
    id: int
    has_embedding: bool


def find_guess_words(db: Session, keys: list[str]) -> dict[str, GuessWord]:
    """The guesses that are vocabulary words, saying whether each has a vector, without
    fetching it."""
    rows = db.execute(
        text(
            """
            SELECT
                vocabulary_words.id,
                vocabulary_words.normalised,
                word_embeddings.vocabulary_word_id IS NOT NULL AS has_embedding
            FROM vocabulary_words
            LEFT JOIN word_embeddings
                ON word_embeddings.vocabulary_word_id = vocabulary_words.id
            WHERE vocabulary_words.normalised = ANY(:keys)
            """
        ),
        {"keys": keys},
    ).mappings()
    return {
        row["normalised"]: GuessWord(row["id"], row["has_embedding"]) for row in rows
    }


def find_close_tokens(
    db: Session,
    song_id: int,
    guess_word_ids: list[int],
    thresholds: dict[str, Thresholds],
) -> list[tuple[int, int, str, str, float]]:
    """Every pair of a guess and one of the song's word tokens whose similarity reaches the
    token's section's lower threshold, as (guess word id, token id, section, displayed text,
    similarity). Only these rows leave the database, never the vectors."""
    rows = db.execute(
        text(
            """
            SELECT
                guesses.vocabulary_word_id AS guess_word_id,
                song_tokens.id AS token_id,
                song_tokens.section,
                song_tokens.raw_text,
                1 - (word_embeddings.embedding <=> guesses.embedding) AS similarity
            FROM song_tokens
            JOIN word_embeddings
                ON word_embeddings.vocabulary_word_id = song_tokens.vocabulary_word_id
            JOIN word_embeddings AS guesses
                ON guesses.vocabulary_word_id = ANY(:guess_word_ids)
            WHERE
                song_tokens.song_id = :song_id
                AND song_tokens.token_type = 'word'
                AND 1 - (word_embeddings.embedding <=> guesses.embedding) >= CASE
                    WHEN song_tokens.section = 'title' THEN :title_floor
                    ELSE :lyrics_floor
                END
            """
        ),
        {
            "song_id": song_id,
            "guess_word_ids": guess_word_ids,
            "title_floor": lowest_threshold(thresholds["title"]),
            "lyrics_floor": lowest_threshold(thresholds["lyrics"]),
        },
    ).mappings()
    return [
        (
            row["guess_word_id"],
            row["token_id"],
            row["section"],
            row["raw_text"],
            float(row["similarity"]),
        )
        for row in rows
    ]


def lowest_threshold(section_thresholds: Thresholds) -> float:
    # A reveal threshold below the hint threshold still reveals, so filter by the lower.
    return min(section_thresholds.match, section_thresholds.reveal)


def find_matching_tokens(
    db: Session, song_id: int, keys: list[str]
) -> list[tuple[str, int, str]]:
    """The song's word tokens whose word is one of these keys, as (key, token id, text)."""
    rows = db.execute(
        text(
            """
            SELECT
                vocabulary_words.normalised,
                song_tokens.id AS token_id,
                song_tokens.raw_text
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
    return [(row["normalised"], row["token_id"], row["raw_text"]) for row in rows]

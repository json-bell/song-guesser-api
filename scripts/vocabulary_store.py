"""Reads and writes for the vocabulary tables, shared by the seeding scripts."""

from collections.abc import Iterable, Sequence

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.language.embedder import Embedding


def insert_words(session: Session, keys: Iterable[str]) -> None:
    """Add any of these keys not already in `vocabulary_words`."""
    rows = [{"key": key} for key in keys]
    if not rows:
        return
    session.execute(
        text(
            """
            INSERT INTO vocabulary_words (normalised)
            VALUES (:key)
            ON CONFLICT (normalised) DO NOTHING
            """
        ),
        rows,
    )


def word_ids(session: Session, keys: Iterable[str]) -> dict[str, int]:
    rows = session.execute(
        text(
            """
            SELECT normalised, id
            FROM vocabulary_words
            WHERE normalised = ANY(:keys)
            """
        ),
        {"keys": list(keys)},
    )
    return {key: word_id for key, word_id in rows}


def words_without_embeddings(session: Session) -> list[tuple[int, str]]:
    rows = session.execute(
        text(
            """
            SELECT vocabulary_words.id, vocabulary_words.normalised
            FROM vocabulary_words
            LEFT JOIN word_embeddings
                ON word_embeddings.vocabulary_word_id = vocabulary_words.id
            WHERE word_embeddings.vocabulary_word_id IS NULL
            ORDER BY vocabulary_words.id
            """
        )
    )
    return [(word_id, key) for word_id, key in rows]


def insert_embeddings(
    session: Session, rows: Sequence[tuple[int, Embedding, str]]
) -> None:
    """Rows of (vocabulary word id, vector, the fastText form it came from)."""
    if not rows:
        return
    session.execute(
        text(
            """
            INSERT INTO word_embeddings (vocabulary_word_id, embedding, embedded_form)
            VALUES (:word_id, :embedding, :form)
            """
        ),
        [
            {"word_id": word_id, "embedding": embedding, "form": form}
            for word_id, embedding, form in rows
        ],
    )

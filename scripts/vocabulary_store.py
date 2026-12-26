"""Reads and writes for the vocabulary tables, shared by the seeding scripts.

Inserts are multi-row: each batch is one statement taking arrays (`unnest`), so seeding
200k rows makes ~200 round trips instead of 200k. That matters most against a remote
database, where every round trip costs tens of milliseconds.
"""

from collections.abc import Iterable, Sequence
from itertools import batched

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.language.embedder import Embedding

# Rows per insert statement. Each batch is one statement with a few array parameters, so
# Postgres's 65,535-parameter limit never applies; this keeps each statement's payload
# (~3MB of vectors as text) moderate.
INSERT_BATCH_SIZE = 1_000


# pgvector's text form, `[0.1,0.2,…]`. `%.9g` is enough digits to round-trip a 32-bit float
# exactly (pgvector stores float32), and formats ~3.5× faster than `str()` per value.
_VECTOR_FORMAT = "[" + ",".join(["%.9g"] * 300) + "]"


def vector_literal(embedding: Embedding) -> str:
    """A vector as pgvector text, so a batch can be sent as one `text[]`."""
    return _VECTOR_FORMAT % tuple(embedding)


def insert_words(session: Session, keys: Iterable[str]) -> None:
    """Add any of these keys not already in `vocabulary_words`."""
    for batch in batched(keys, INSERT_BATCH_SIZE):
        session.execute(
            text(
                """
                INSERT INTO vocabulary_words (normalised)
                SELECT unnest(CAST(:keys AS text[]))
                ON CONFLICT (normalised) DO NOTHING
                """
            ),
            {"keys": list(batch)},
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
    for batch in batched(rows, INSERT_BATCH_SIZE):
        word_ids, embeddings, forms = zip(*batch)
        session.execute(
            text(
                """
                INSERT INTO word_embeddings (vocabulary_word_id, embedding, embedded_form)
                SELECT *
                FROM unnest(
                    CAST(:word_ids AS bigint[]),
                    CAST(:embeddings AS vector[]),
                    CAST(:forms AS text[])
                )
                """
            ),
            {
                "word_ids": list(word_ids),
                "embeddings": [vector_literal(embedding) for embedding in embeddings],
                "forms": list(forms),
            },
        )

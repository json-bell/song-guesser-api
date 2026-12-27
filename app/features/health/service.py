from sqlalchemy import text
from sqlalchemy.orm import Session

from .schemas import VocabularyHealthResponse

# The counts show the full gap; the list only needs to say where to start looking.
MAX_MISSING_WORDS = 50


def check_vocabulary(db: Session) -> VocabularyHealthResponse:
    counts = (
        db.execute(
            text(
                """
                SELECT
                    (SELECT count(*) FROM vocabulary_words) AS words,
                    (SELECT count(*) FROM word_embeddings) AS embedded
                """
            )
        )
        .mappings()
        .one()
    )
    missing = db.execute(
        text(
            """
            SELECT words.normalised
            FROM vocabulary_words AS words
            LEFT JOIN word_embeddings AS embeddings
                ON embeddings.vocabulary_word_id = words.id
            WHERE embeddings.vocabulary_word_id IS NULL
            ORDER BY words.id
            LIMIT :limit
            """
        ),
        {"limit": MAX_MISSING_WORDS},
    ).scalars()
    return VocabularyHealthResponse(
        words=counts["words"], embedded=counts["embedded"], missing=list(missing)
    )

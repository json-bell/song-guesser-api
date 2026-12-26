"""Step 3, `make embed-words`: a vector for every word that doesn't have one yet.

Only words added since the last run are embedded, so after adding a song this embeds just
its new words. Loads the 7GB model (stop the API server first), but only if there's work.
"""

from itertools import batched
from typing import Protocol

from sqlalchemy.orm import Session

from app.infra.db import SessionLocal
from app.language.embedder import Embedding, FastTextEmbedder
from app.language.vocabulary import choose_embedded_forms
from scripts.vocabulary_store import insert_embeddings, words_without_embeddings

# Vectors are built and inserted in batches, so 200k of them never sit in memory at once.
BATCH_SIZE = 5_000


class WordModel(Protocol):
    def embed(self, text: str) -> Embedding: ...

    def words_with_counts(self) -> list[tuple[str, int]]: ...


def embed_missing_words(session: Session, model: WordModel) -> int:
    """Embed every word without a vector; returns how many were embedded."""
    missing = words_without_embeddings(session)
    if not missing:
        return 0

    forms = choose_embedded_forms(
        model.words_with_counts(), {key for _, key in missing}
    )
    for batch in batched(missing, BATCH_SIZE):
        insert_embeddings(
            session,
            [(word_id, model.embed(forms[key]), forms[key]) for word_id, key in batch],
        )

    remaining = len(words_without_embeddings(session))
    if remaining:
        raise RuntimeError(f"{remaining} words are still without an embedding")
    return len(missing)


def main() -> None:
    with SessionLocal() as session:
        if not words_without_embeddings(session):
            print("Every word already has an embedding.")
            return
        print("Loading the model...")
        embedded = embed_missing_words(session, FastTextEmbedder())
        session.commit()
    print(f"Embedded {embedded:,} words.")


if __name__ == "__main__":
    main()

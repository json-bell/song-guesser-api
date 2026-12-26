"""Step 1, `make seed-words`: the most common usable keys from fastText's word list.

Loads the 7GB model for its word list (not its vectors): stop the API server first.
Safe to re-run: existing words are skipped.
"""

from app.infra.db import SessionLocal
from app.language.embedder import FastTextEmbedder
from app.language.vocabulary import VOCABULARY_SIZE, common_keys
from scripts.vocabulary_store import insert_words


def main() -> None:
    print("Loading the model...")
    model = FastTextEmbedder()
    keys = common_keys(word for word, _ in model.words_with_counts())
    print(
        f"Inserting {len(keys):,} common words (VOCABULARY_SIZE {VOCABULARY_SIZE:,})..."
    )

    with SessionLocal() as session:
        insert_words(session, keys)
        session.commit()
    print("Done.")


if __name__ == "__main__":
    main()

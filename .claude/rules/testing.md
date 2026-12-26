---
paths:
  - "tests/**"
---

## Testing conventions

- pytest; tests mirror `app/` (`tests/language/` ↔ `app/language/`, `tests/features/` ↔
  `app/features/`). Group related cases in `class Test<Thing>:`.
- `tests/language/` must stay DB- and model-free — run with `.venv/bin/python -m pytest tests/language -q`.
- Endpoint tests use FastAPI `TestClient` (the `client` fixture, which returns server errors
  as 500s). Guesses read vectors from the database, so a guessable word needs inserting with
  `insert_vocabulary`, even if it's only a guess (`hi`, `bold`). Add words to `FAKE_VECTORS`;
  `tests/helpers/embeddings.py` builds one-hot or given-similarity vectors. Vectors are stored
  as 32-bit floats: a similarity of 0.7 comes back as 0.6999…, so compare with `pytest.approx`
  and keep thresholds clear of the exact value.
- Seeding-script tests live in `tests/scripts/` (reusing the DB fixtures) and pass a fake
  model with `words_with_counts()` and `embed()`, never fastText.
- Fixtures insert explicit IDs, so ID sequences start at 1: give rows added in a test an
  explicit ID too.
- DB-backed tests need Postgres + pgvector and truncate tables. They run against the
  `*_test` database from `.env.test` (`tests/conftest.py` sets `ENV=test`). DB fixtures live in
  `tests/features/conftest.py` so `tests/language/` never needs a DB — keep them out of the root
  conftest.
- Seed fixtures must satisfy the schema: `songs.external_song_id` is `NOT NULL UNIQUE`, and
  `song_tokens.vocabulary_word_id` must reference an inserted `vocabulary_words` row, and a
  word needs a `word_embeddings` row for guesses to score against it (`insert_vocabulary`
  writes both).
- Assert against the real response shape in `docs/api-contract.md` (`token_id`, `token_type`,
  `length`/`content`), and remember exact matches land in `reveals`, not `similarities`.

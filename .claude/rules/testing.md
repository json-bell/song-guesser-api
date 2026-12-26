---
paths:
  - "tests/**"
---

## Testing conventions

- pytest; tests mirror `app/` (`tests/language/` ↔ `app/language/`, `tests/features/` ↔
  `app/features/`). Group related cases in `class Test<Thing>:`.
- `tests/language/` must stay DB- and model-free — run with `.venv/bin/python -m pytest tests/language -q`.
- Endpoint tests use FastAPI `TestClient` (not as a context manager, so the lifespan doesn't
  load fastText) with `app.dependency_overrides[get_embed_service]` wrapping `FakeEmbedder`.
  Add words to `FAKE_VECTORS`; `tests/helpers/embeddings.py` builds one-hot or
  given-similarity vectors.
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

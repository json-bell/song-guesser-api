---
paths:
  - "tests/**"
---

## Testing conventions

- pytest; tests mirror `app/` (`tests/language/` ↔ `app/language/`, `tests/features/` ↔
  `app/features/`). Group related cases in `class Test<Thing>:`.
- `tests/language/` must stay DB- and model-free — run with `.venv/bin/python -m pytest tests/language -q`.
- Endpoint tests use FastAPI `TestClient` with `app.dependency_overrides` for `get_db` and
  `get_embed_service`. Never load the real fastText model in tests; use a fake embedder that
  returns deterministic one-hot 300-dim vectors.
- DB-backed tests need Postgres + pgvector and truncate tables. Until `settings.py` honours
  `ENV=test`/`.env.test`, they run against the **dev** database — don't run them without the
  user's go-ahead. Keep DB fixtures non-autouse so unit tests don't require a DB.
- Seed fixtures must satisfy the schema: `songs.external_song_id` is `NOT NULL UNIQUE`, and
  `song_tokens.vocabulary_word_id` must reference an inserted `vocabulary_words` row.
- Assert against the real response shape in `docs/api-contract.md` (`token_id`, `token_type`,
  `length`/`content`), and remember exact matches land in `reveals`, not `similarities`.

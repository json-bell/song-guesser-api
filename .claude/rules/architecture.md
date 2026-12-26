---
paths:
  - "app/**"
---

## Architecture conventions

- `app/language/` is pure: text processing, vocabulary rules, the seeding embedder. No FastAPI, SQLAlchemy or
  settings imports — keeps it unit-testable without a DB or the 7GB model.
- New features go in `app/features/<name>/` as `router.py` (HTTP only, thin) → `service.py`
  (logic + SQL) → `schemas.py` (pydantic request/response models). Register the router in
  `app/main.py`.
- DB access is raw SQL through `sqlalchemy.text()` with named params (`:song_id`) and
  `.mappings()`; there are no ORM models. Get a session via `Depends(get_db)`.
- The API never loads fastText: guesses read precomputed vectors from `word_embeddings`.
  `FastTextEmbedder` is only for the seeding scripts; the vocabulary rules
  (`app/language/vocabulary.py`) take its word list as plain data, so they stay testable.
- Guess similarity is computed in SQL (pgvector `<=>`), never by fetching vectors to Python:
  return only IDs, text and scores from the guess path.
- Domain errors are exceptions in `app/infra/exceptions/errors.py` mapped to HTTP responses in
  `handlers.py` — raise those from services rather than `HTTPException`.
- Response models must never leak hidden lyric words (layout exposes `length` only for words).
- Any change to routes or response fields → update `docs/api-contract.md` in the same change.

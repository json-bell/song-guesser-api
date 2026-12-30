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
  `.mappings()`; there are no ORM models. Get a session via `Depends(get_db, scope="function")`,
  which gives the connection back before the response is sent.
- The API never loads fastText: guesses read precomputed vectors from `word_embeddings`.
  `FastTextEmbedder` is only for the seeding scripts; the vocabulary rules
  (`app/language/vocabulary.py`) take its word list as plain data, so they stay testable.
- Guess similarity is computed in SQL (pgvector `<=>`), never by fetching vectors to Python:
  return only IDs, text and scores from the guess path.
- Domain errors subclass `DomainError` (`app/infra/exceptions/errors.py`), setting
  `status_code` and `code`; one handler writes `{detail, code}` for all of them, and a
  catch-all middleware turns anything else into `500 internal_error`. Raise those from services rather
  than `HTTPException`; a new error is a new subclass plus a row in the contract's Errors
  table.
- Response models must never leak hidden lyric words (layout exposes `length` only for words).
- Any change to routes or response fields → update `docs/api-contract.md` in the same change.

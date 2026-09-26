---
paths:
  - "app/**"
---

## Architecture conventions

- `app/language/` is pure: text processing, embeddings, similarity. No FastAPI, SQLAlchemy or
  settings imports — keeps it unit-testable without a DB or the 7GB model.
- New features go in `app/features/<name>/` as `router.py` (HTTP only, thin) → `service.py`
  (logic + SQL) → `schemas.py` (pydantic request/response models). Register the router in
  `app/main.py`.
- DB access is raw SQL through `sqlalchemy.text()` with named params (`:song_id`) and
  `.mappings()`; there are no ORM models. Get a session via `Depends(get_db)`.
- The embedder is a singleton on `app.state`, reached only via `Depends(get_embed_service)` so
  tests can override it. Depend on the `EmbedService`/`TextEmbedder` protocol, not fastText.
- Domain errors are exceptions in `app/infra/exceptions/errors.py` mapped to HTTP responses in
  `handlers.py` — raise those from services rather than `HTTPException`.
- Response models must never leak hidden lyric words (layout exposes `length` only for words).
- Any change to routes or response fields → update `docs/api-contract.md` in the same change.

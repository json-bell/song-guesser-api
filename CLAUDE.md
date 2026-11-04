# Project instructions for Claude Code

## Project overview

Backend for **Swiftle**, a Pedantle-style Taylor Swift lyric guessing game. FastAPI serves a
song's lyric *layout* (word lengths + punctuation, never the hidden words) and scores each
guessed word against every lyric word by cosine similarity of pretrained fastText embeddings
(`cc.en.300.bin`, 300-dim), stored in Postgres via pgvector. The backend is **stateless** —
per-player game state lives entirely in the frontend (`../song-guesser-app`, separate repo).

- Entry point: `app/main.py` (`create_application`; loads the fastText model once in `lifespan`).
- Layout: `app/features/<feature>/` (router → service → schemas), `app/infra/` (db session,
  settings, DI, exception handlers), `app/language/` (tokenising, normalising, embeddings,
  similarity — no FastAPI/DB imports). Queries are raw SQL via `sqlalchemy.text()`, no ORM models.
- Data: `data/songs/*.json` (raw lyrics, committed) → `make seed` → `songs`, `song_tokens`,
  `vocabulary_words`, `lemmas` tables (`sql/001_create_schema.sql`).

**Read before changing endpoints or response shapes:** `docs/api-contract.md` — it's the
single source of truth the frontend repo points at. Deeper design: `docs/architecture.md`.

## Commands

These are the real, verified commands for this repo. Don't guess alternatives — if a command
below is wrong or missing, fix this section rather than trying variations. Make targets call
`.venv/bin/` tools directly, so the venv doesn't need activating.

| Task               | Command                                                        |
| ------------------ | -------------------------------------------------------------- |
| Format             | `make format` (ruff format, whole repo)                        |
| Lint + typecheck   | `make lint` (flake8 then mypy over `app tests`)                |
| Test — all         | `make test` (DB tests use `swiftle_test` via `.env.test`)      |
| Test — no DB       | `.venv/bin/python -m pytest tests/language -q` (pure unit tests) |
| Pre-commit (all)   | `make check` (ruff format, flake8, mypy, pytest — also a git hook) |
| Dev server         | `make start` (uvicorn :8000) — user runs it; don't start it    |
| Rebuild DB + seed  | `make reset-db` (drops `swiftle`, recreates, `init-db`, `seed`) — user runs it; see RAM gotcha |
| Download model     | `make download-model` (~7GB into `models/`, gitignored)         |
| Re-fetch lyrics    | `make download-songs` (idempotent; re-run on HTTP 429)          |

The user runs the dev server in their own terminal; assume it's up on :8000 (it reloads on
save) and ask if it looks down. `--reload` also picks up branch switches, so the running server
runs whatever branch is checked out. Read-only `curl` checks against it are fine.

No standalone `typecheck` target exists. Ruff formats to 88 columns (`ruff.toml`); flake8
allows 120 (`setup.cfg`).

## Gotchas

- **`ENV=test` selects `.env.test`** (`app/infra/settings.py`); `tests/conftest.py` sets it, and
  DB fixtures refuse to run unless the database name ends in `_test`. An exported
  `DATABASE_URL` still overrides both env files.
- **The embedder loads a 7GB model** at app startup and in `scripts/import_song.py` at import
  time. Tests must override `get_embed_service` with a fake rather than load it.
- **RAM: only one copy of the model fits** (15GB machine). Never seed while `make start` is
  running: ask the user to stop it, run `make reset-db`, and restart. A seed takes a few
  minutes.
- **Requires Postgres 16 + pgvector** (`postgresql-16-pgvector`); `DATABASE_URL` in `.env`
  (dev) and `.env.test` (tests).
- **Schema changes** (no migrations yet): edit `sql/001_create_schema.sql`, then rebuild the
  test DB yourself, which is safe because it's test-only:
  `dropdb swiftle_test && createdb swiftle_test && ENV=test make init-db`. The dev DB needs
  the user's `make reset-db`.
- `app/language/song.py` (`Song`, reads `app/data/parsed-songs/`) is legacy from the
  pre-database JSON-file approach and isn't used by the API.
- `app/language/lemmatiser.py` is a stub (returns the word). `import_song.py` inserts a
  `lemmas` row per *new vocabulary word* without `ON CONFLICT` — fine while lemma == word, but
  it will hit the `UNIQUE(lemma)` constraint as soon as real lemmatising lands.

## Keeping docs current

Update docs in the same change as the code:

- Endpoint, query param or response field change → `docs/api-contract.md` (and note it for the
  frontend repo if it breaks the app).
- Schema, token model, or similarity/reveal logic change → `docs/architecture.md`.
- New/changed Make target → the Commands table above.
- Area-specific conventions → the matching `.claude/rules/*.md`.

Run the `update-docs` skill (`/update-docs`) before finishing a branch to check for drift.
Keep this file short: detail goes in `docs/`, not here.

## Notes & archive

- `docs/notes/` — the user's personal notes (e.g. the ChatGPT conversation link). Leave as-is.
- `docs/archive/` — **gitignored**, local-only raw ChatGPT planning output. Historical; the
  useful parts were extracted into `docs/`. Don't treat it as current, don't commit it.

# Project instructions for Claude Code

## Project overview

Backend for **Swiftle**, a Pedantle-style Taylor Swift lyric guessing game. FastAPI serves a
song's lyric *layout* (word lengths + punctuation, never the hidden words) and scores each
guessed word against every lyric word by cosine similarity of pretrained fastText embeddings
(`cc.en.300.bin`, 300-dim), precomputed at seed time and stored in Postgres via pgvector. The
API never loads the model. The backend is **stateless** —
per-player game state lives entirely in the frontend (`../song-guesser-app`, separate repo).

- Entry point: `app/main.py` (`create_application`).
- Layout: `app/features/<feature>/` (router → service → schemas), `app/infra/` (db session,
  settings, DI, exception handlers), `app/language/` (tokenising, normalising, vocabulary
  rules, the seeding-only embedder — no FastAPI/DB imports). Guess similarity runs in
  Postgres (pgvector). Queries are raw SQL via `sqlalchemy.text()`, no ORM models.
- Data: fastText's word list + `data/songs/*.json` (raw lyrics, committed) → `make seed` →
  `songs`, `song_tokens`, `vocabulary_words`, `word_embeddings` (`sql/001_create_schema.sql`).

**Read before changing endpoints or response shapes:** `docs/api-contract.md` — it's the
single source of truth the frontend repo points at. Deeper design: `docs/architecture.md`.

## Commands

These are the real, verified commands for this repo. Don't guess alternatives — if a command
below is wrong or missing, fix this section rather than trying variations. Make targets call
`.venv/bin/` tools directly, so the venv doesn't need activating.

| Task               | Command                                                        |
| ------------------ | -------------------------------------------------------------- |
| Install            | `make install` (`requirements-dev.txt`)                        |
| Format             | `make format` (ruff format, whole repo)                        |
| Lint + typecheck   | `make lint` (flake8 then mypy over `app tests`)                |
| Test — all         | `make test` (DB tests use `swiftle_test` via `.env.test`)      |
| Test — no DB       | `.venv/bin/python -m pytest tests/language -q` (pure unit tests) |
| Pre-commit (all)   | `make check` (ruff format, flake8, mypy, pytest — also a git hook) |
| Dev server         | `make start` (uvicorn :8000) — user runs it; don't start it    |
| Rebuild DB + seed  | `make reset-db` (drops `swiftle`, recreates, `init-db`, `seed`) — user runs it; see RAM gotcha |
| Seed, step by step | `make seed-words` (200k common words; model) → `make seed-songs` (songs + missing words; no model) → `make embed-words` (vectors for words without one; model). `make seed` runs all three |
| Add a song         | Add its file to `data/songs/` and a line with the next free ID to `data/song_ids.json`, then `make reset-db` (`seed-songs` can't add to a filled database yet). For the daily song too: once it's live, add a rule in `app/features/songs/daily.py` |
| Copy the DB        | `make dump-db` (→ `dumps/swiftle.dump`, gitignored) then `make restore-db TARGET_URL=…` (replaces the target's tables; refuses the app's own DB). How production (Neon) gets seeded |
| Download model     | `make download-model` (~7GB into `models/`, gitignored)         |
| Re-fetch lyrics    | `make download-songs` (idempotent; re-run on HTTP 429)          |

The user runs the dev server in their own terminal; assume it's up on :8000 (it reloads on
save) and ask if it looks down. `--reload` also picks up branch switches, so the running server
runs whatever branch is checked out. Read-only `curl` checks against it are fine.

CI (`.github/workflows/ci.yml`) runs the format check, lint and tests on every push, plus an
install of `requirements.txt` alone.

No standalone `typecheck` target exists. Ruff formats to 88 columns (`ruff.toml`); flake8
allows 120 (`setup.cfg`).

## Production

- **API on Render** (free, Frankfurt): <https://song-guesser-api-3c2b.onrender.com>. It deploys
  `main` once CI passes. Settings live in Render's dashboard.
- **Data on Neon** (free, Frankfurt). The API only reads it. To update it: change the local
  database, `make dump-db`, `source .env.prod`, `make restore-db TARGET_URL="$NEON_URL"`
  (~5 minutes; user-run). Never edit tables in Neon by hand: a restore overwrites them.
- **`.env.prod` holds `NEON_URL`** and is gitignored. Never put that string in `.env` or
  `.env.test`, or export it as `DATABASE_URL`: the API, `dump-db` or the tests would use production.
- **Render's health check must stay `/health/`.** `/health/db` would keep Neon awake and use up
  its free hours.

## Gotchas

- **Dependencies:** `requirements.txt` is what the running API needs (all production installs);
  `requirements-dev.txt` adds seeding, tests and linting. Both list direct dependencies only;
  `constraints.txt` pins every version. To add one: list it in the right file, `make install`,
  `make freeze`. Nothing `app/main.py` imports may need a dev-only package.
- **Python version:** `.python-version`, read by CI and Render.
- **Settings:** env vars, listed in `.env.example`. `CORS_ORIGINS` is optional.
- **`ENV=test` selects `.env.test`** (`app/infra/settings.py`); `tests/conftest.py` sets it, and
  DB fixtures refuse to run unless the database name ends in `_test`. An exported
  `DATABASE_URL` still overrides both env files.
- **Only `seed-words` and `embed-words` load the 7GB model** (`FastTextEmbedder`); loading it
  and walking its 2M-word list takes ~25s. The API and `seed-songs` never load it, and tests
  pass a fake model to the seeding functions.
- **RAM: only one copy of the model fits** (15GB machine). The API no longer loads it, so
  seeding can run alongside `make start`.
- **Requires Postgres 18 + pgvector** (`postgresql-18-pgvector`), as in CI and production; `DATABASE_URL` in `.env`
  (dev) and `.env.test` (tests).
- **Schema changes** (no migrations yet): edit `sql/001_create_schema.sql`, then rebuild the
  test DB yourself, which is safe because it's test-only:
  `dropdb swiftle_test && createdb swiftle_test && ENV=test make init-db`. The dev DB needs
  the user's `make reset-db`.
- `app/language/song.py` (`Song`, reads `app/data/parsed-songs/`) is legacy from the
  pre-database JSON-file approach and isn't used by the API.
- `scripts/analysis/` holds one-off checks run during 013's planning (vocabulary filtering,
  casing); their output goes to `reports/` (gitignored).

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

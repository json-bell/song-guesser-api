---
paths:
  - "scripts/**"
  - "sql/**"
  - "data/**"
---

## Data pipeline conventions

- Flow: `make download-songs` → `data/songs/<external_id>.json`
  (`{song_id, song_title, lyrics}`) → `make reset-db` (drop DB, `init-db`, `seed`). See
  `docs/architecture.md` § Import pipeline.
- Scripts run as modules from the repo root (`python -m scripts.<name>`) so `app.*` imports work.
- `data/songs/` is committed on purpose (seeding must not depend on the third-party API). Keep
  downloads idempotent (skip existing files) and rate-limited.
- The JSON files are the **true record of the API's response**: never edit or clean them. Fix
  text at import via `clean_text()`, and list each quirk in `docs/architecture.md`.
- Schema lives in `sql/001_create_schema.sql`; there's no migration tool (alembic is installed
  but unused). Schema changes currently mean editing the SQL and `make reset-db`; if adding
  numbered files, `scripts/init_db.py` only runs `001` today — update it.
- `init_db.py` splits the SQL on `;` — don't use semicolons inside function bodies/strings.
- Importing loads the 7GB fastText model at module import (`scripts/import_song.py`).
- Tokenising/normalising must go through `app/language/` so imported vocabulary matches how
  guesses are normalised at runtime. Changing `clean_text()`, `normalise()` or tokenising
  requires a re-seed.
- Schema or pipeline change → update `docs/architecture.md`.

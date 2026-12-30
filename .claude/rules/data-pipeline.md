---
paths:
  - "scripts/**"
  - "sql/**"
  - "data/**"
---

## Data pipeline conventions

- Flow: `make download-songs` → `data/songs/<external_id>.json`
  (`{song_id, song_title, lyrics}`) → `make reset-db` (drop DB, `init-db`, `seed`), where
  `seed` = `seed-words` → `seed-songs` → `embed-words`. See `docs/architecture.md` § Import
  pipeline.
- Scripts run as modules from the repo root (`python -m scripts.<name>`) so `app.*` imports work.
- `data/songs/` is committed on purpose (seeding must not depend on the third-party API). Keep
  downloads idempotent (skip existing files) and rate-limited.
- `data/song_ids.json` maps **our permanent song IDs** to their lyrics files. Links and saved games
  use these IDs: never change or reuse one. A new song gets the next free number. Changing
  lyrics source means pointing each ID at its new file. `seed-songs` stops before writing
  anything if a file is unlisted, missing or listed twice.
- The JSON files in `data/songs/` are the **true record of the API's response**: never edit or clean them. Fix
  text at import via `clean_text()`, and list each quirk in `docs/architecture.md`.
- Schema lives in `sql/001_create_schema.sql`; there's no migration tool (alembic is installed
  but unused). Schema changes currently mean editing the SQL and `make reset-db`; if adding
  numbered files, `scripts/init_db.py` only runs `001` today — update it.
- `init_db.py` splits the SQL on `;` — don't use semicolons inside function bodies/strings.
- Only `seed-words` and `embed-words` load the 7GB model; `seed-songs` must stay model-free.
  Shared table reads/writes live in `scripts/vocabulary_store.py`; the rules (usable keys,
  `VOCABULARY_SIZE`, `RAW_FORM_MIN_FREQUENCY_RATIO`) in `app/language/vocabulary.py`.
- `seed-words` and `embed-words` only add what's missing, so they're safe to re-run. `seed-songs`
  isn't: it stops at the first song already stored (workspace ticket 018).
- Remote databases (Neon) are filled with `make dump-db` + `make restore-db TARGET_URL=…`, not
  by running the seeding scripts against them.
- Inserts are multi-row (`unnest` over array parameters, batches of `INSERT_BATCH_SIZE`):
  never insert row by row in a loop, which costs one round trip per row.
- Tokenising/normalising must go through `app/language/` so imported vocabulary matches how
  guesses are normalised at runtime. Changing `clean_text()`, `normalise()` or tokenising
  requires a re-seed.
- Schema or pipeline change → update `docs/architecture.md`.

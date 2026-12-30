# Architecture

Design intent plus how the current code implements it. Distilled from the original planning
docs (now in the gitignored `docs/archive/`) and checked against the code as of 2026-09.

## Game concept

Players see a song's lyrics as blanks — word lengths and punctuation visible, words hidden.
Each guessed word is compared semantically with every lyric word. For each hidden word the
frontend shows the closest guess so far, coloured by similarity; an exact match reveals the
word, and repeated words (`love love love`) all reveal at once.

## Principles

- **Stateless backend.** No sessions, no per-player storage. The backend owns song data,
  embeddings and similarity; the frontend owns best-guess-per-word, reveals and guess history.
- **Immutable layout.** A song is tokenised once at import; token order/formatting never change.
  Layout (what to render) is kept separate from game state (what the player has found).
- **Shared vocabulary.** Embeddings belong to unique normalised words (`vocabulary_words`), not
  to song positions — each word is embedded once across all songs.
- **A word is separate from its vector.** `vocabulary_words` says "this is a word";
  `word_embeddings` holds its vector. Words can be listed (from fastText's word list, or from
  songs) without the model, and embedded later in their own step.
- **Pretrained embeddings, no training, none at runtime.** fastText `cc.en.300.bin`: the
  lyric corpus is far too small to train on. Vectors are precomputed for the 200k most common
  words plus every lyric word; the API never loads the 7GB model. Reasoning: the workspace's
  `docs/planning/vocab-words/`.

## Data model (`sql/001_create_schema.sql`)

```
songs (id, title, raw_lyrics, external_song_id UNIQUE)
  └─< song_tokens (song_id, section title|lyrics, token_index, token_type word|formatting,
                   raw_text, word_length, vocabulary_word_id → vocabulary_words,
                   UNIQUE(song_id, section, token_index))
vocabulary_words (id, normalised UNIQUE)
  └─ word_embeddings (vocabulary_word_id PK → vocabulary_words, embedding VECTOR(300),
                      embedded_form)   -- at most one per word; the fastText spelling used
```

The schema enforces that every word token links to a vocabulary word
(`word_has_vocabulary_check`); only formatting tokens have a null link.

## Tokenising (`app/language/words.py`, `tokens.py`)

- At import, `clean_text()` first fixes known source-text quirks (below).
- A word is letters (accented Latin ones included), digits and inside apostrophes
  (`WORD_PATTERN`): an apostrophe is part of a word only between two word characters. Text is split into alternating word / non-word runs, so edge apostrophes
  (`'cause`, `nothin'`, quote marks) join the neighbouring non-word run.
- A word with inside apostrophes is stored as pieces (`split_word`), split the way fastText
  learned contractions: `Can't` → word `Can` (key `can`), formatting `'`, word `t` (key `'t`).
  A later piece's `raw_text` / length exclude the `'`; its key keeps it.
- Runs that are exactly `" "` are **dropped** (the frontend re-inserts spaces between adjacent
  words); every other non-word run (`", "`, `"\n"`, `"!"`) becomes a `formatting` token.
- `normalise()` gives a word's key: `fold()` (lowercase, strip accents: `café` → `cafe`), then
  drop trailing apostrophes (a leading one stays). The displayed `raw_text` keeps accents.
- Guesses: `clean_guess()` (trim, lowercase, plain apostrophes; accents left alone) must match
  `GUESS_PIECE_PATTERN` (`'?[a-z0-9]+'*`), shared with the app's `src/libs/guess.ts`, or the
  guess is rejected (`invalid_guess`). Then `normalise()`. The app splits contractions itself.

### Source text quirks

Oddities in the lyrics API's text, cleaned by `clean_text()` at import. The JSON files keep them
as received. Add new ones here and in `APOSTROPHE_VARIANTS` (or a new list) as they turn up.

| Quirk | Where | Becomes | Why |
| ----- | ----- | ------- | --- |
| Escaped apostrophe `\'` | 15 titles, e.g. `Can\'t` | `'` | `\` isn't a word char, so `Can\'t` split into `Can` + `\` + `'t` |
| Curly apostrophe `’` | 29 titles, e.g. `(Taylor’s version)` | `'` | Same: `Taylor` + `’` + `s` |
| Left curly quote `‘` | Lyrics: `‘tis` | `'` | Same |

## Import pipeline (`scripts/`)

1. `download_all_songs` — fetches `/songs` then `/lyrics/:id` from
   `taylor-swift-api.sarbo.workers.dev` into `data/songs/<id>.json`. Committed to git so seeding
   never depends on the third-party API (~200 songs, ~500KB). Skips existing files; sleeps
   0.25s between calls; re-run after a 429.
2. `init_db` — executes `sql/001_create_schema.sql` statement by statement.
3. `seed_words` (`make seed-words`, loads the model for its word list) — walks fastText's 2M
   words, most common first, keys each like a lyric word (`normalise(clean_text(word))`), keeps
   only **usable keys** (`'?[a-z0-9]+`, the only ones a guess or lyric can produce; shared with
   guess validation), and inserts the first `VOCABULARY_SIZE` (200k) distinct ones (about
   model word #313k). Rules: `app/language/vocabulary.py`.
4. `seed_songs` → `import_song` per listed file (`make seed-songs`, **no model**): insert the song
   with its permanent ID from `data/song_ids.json`, tokenise the title and the lyrics the same way, insert any missing words
   (each word token's key, plus the bare `x` for each piece `'x` so a guess `t` is known), and
   insert `song_tokens` with their `section`. One transaction per song.
5. `embed_words` (`make embed-words`, loads the model) — embeds every word without a vector,
   so adding a song embeds only its new words. Each key's **embedded form** comes from one
   walk of fastText's list with counts: the spelling that is exactly the key, unless the most
   common other spelling is at least `RAW_FORM_MIN_FREQUENCY_RATIO` (5) times as frequent
   (`I` for `i`, but `bell` over `Bell`, `rose` over `rosé`); a key fastText lacks is embedded
   from itself (subwords). Casing in fastText carries meaning (`Bell` sits near surnames,
   `bell` near `ring`), hence the rule. Fails if any word is left without a vector.

`make seed` runs steps 3–5; `make reset-db` drops and recreates the database first.

**Inserts are multi-row** (`scripts/vocabulary_store.py`, `import_song.py`): each batch of
`INSERT_BATCH_SIZE` (1,000) rows, or each song section's tokens, is one statement taking
arrays through `unnest`, never one `INSERT` per row. Vectors go as pgvector text formatted
with `%.9g` (exact for float32). Measured locally: 200k words ~5s, 200k embeddings ~60s, all
220 songs ~12s. Against a remote database this is the difference between ~400 round trips
and ~500k.

**Production is seeded by copying, not by seeding remotely:** seed locally (where the model
is), `make dump-db` (a compressed `pg_dump`), then `make restore-db TARGET_URL=…`, which loads
it with `COPY` in one transaction. The target needs Postgres 18 with pgvector available; `restore-db`
creates the extension separately, since on Neon we may not own it. The dump contains the lyrics: keep it out of anywhere public.

## Daily song (`app/features/songs/daily.py`)

Worked out from the date, with nothing stored. `DAILY_RULES` lists which songs are in the daily and
from when. Each rule plays all its songs in a shuffled order, then reshuffles, and a new rule is a
new shuffle. A rule that has started is never edited, so past days keep their songs. To add
songs: `data/song_ids.json`, then the live database, then a rule with a future date.

## Guess flow (`app/features/game/service.py`)

One guess, or up to 500 at once (`score_guesses`, for loading a saved game), share the same code
(`score_keys`). Validate and normalise, then three queries however many guesses there are; no
vector ever leaves Postgres:

1. **Check** (`find_guess_words`): the id of each guess that's a word, and whether it has a
   vector (not the vector). Not a word → `UnknownWordError` (`422 unknown_word`); no
   vector → `MissingEmbeddingError` (`500 missing_embedding`). Before it, the song must exist
   (`404 song_not_found`). Among several guesses, these errors go in that guess's result.
2. **Vector query** (`find_close_tokens`): pgvector scores the song's word tokens
   against every guess (`1 - (embedding <=> guess)`, the guesses' vectors joined inside the query) and returns only
   those at or above their section's lower threshold (the smaller of hint and reveal).
3. **Word query** (`find_matching_tokens`): the song's tokens whose key is a guess or
   `'` + guess.

Python merges by guess and token ID: a word match or similarity ≥ the reveal threshold is a reveal;
otherwise similarity ≥ the hint threshold is a hint. Both lists are ordered by token ID.
A guess moves a few hundred bytes instead of ~0.5MB of vectors (ticket 014). No vector index:
each query only scans one song's ~400 tokens. 500 guesses on the longest song take about 0.4s.

## Database connections (`app/infra/dependencies.py`)

At most 10 requests use the database at a time; the rest wait at `database_slot`, holding nothing.
Keep that number below the connection pool's 15. Without it, about 55 requests at once
deadlocked: 40 held every worker thread while waiting for a connection, and the 15 with
connections needed a thread to finish (ticket 038).

## Open questions / future ideas

From the original plan, still undecided:

- Final hint / reveal thresholds (and an "auto-reveal" tier for near-identical forms such as
  plurals, possibly via real lemmatising) and the colour scale.
- Daily challenge vs random-song mode; scoring, difficulty, leaderboards, more artists.

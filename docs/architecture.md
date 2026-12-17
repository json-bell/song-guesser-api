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
- **Pretrained embeddings, no training.** fastText `cc.en.300.bin`: the lyric corpus is far too
  small to train on, and fastText's subword model handles plurals/conjugations reasonably.
  Only the guess is embedded at runtime.

## Data model (`sql/001_create_schema.sql`)

```
songs (id, title, raw_lyrics, external_song_id UNIQUE)
  └─< song_tokens (song_id, section title|lyrics, token_index, token_type word|formatting,
                   raw_text, word_length, vocabulary_word_id → vocabulary_words,
                   UNIQUE(song_id, section, token_index))
vocabulary_words (normalised_word UNIQUE, embedding VECTOR(300), lemma_id → lemmas)
lemmas (lemma UNIQUE)          -- lemmatiser is a stub; lemma == normalised word for now
```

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
3. `import_all_songs` → `import_song` per file: upsert the song on `external_song_id`, tokenise
   the title and the lyrics the same way, look up / create a `vocabulary_words` row (embedding
   it) per new normalised word, insert `song_tokens` with their `section`. One transaction per
   song.

## Guess flow (`app/features/game/service.py`)

normalise guess (reject inside apostrophes) → embed → load all word tokens of the song with
their embeddings → per token: key equals the guess or `'` + guess → reveal; else cosine similarity in Python; `≥ threshold` → similarity
match. This is O(words in song) per guess — fine at ~200 songs. Future option: push the
similarity into SQL with pgvector's `<=>` operator (plus an ANN index if needed).

## Open questions / future ideas

From the original plan, still undecided:

- Final hint / reveal thresholds (and an "auto-reveal" tier for near-identical forms such as
  plurals, possibly via real lemmatising) and the colour scale.
- Daily challenge vs random-song mode; scoring, difficulty, leaderboards, more artists.

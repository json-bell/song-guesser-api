# API contract

Single source of truth for the HTTP interface between this API and `song-guesser-app`.
Update this in the same change as any router/schema change. Source: `app/features/*/router.py`
and `app/features/game/schemas.py`.

Base URL (frontend reads it from `NEXT_PUBLIC_API_URL`): local dev `http://localhost:8000`,
production `https://song-guesser-api-3c2b.onrender.com`. Production sleeps after 15 idle minutes,
so the first request after that can take about a minute.
CORS allows the exact origins in the API's `CORS_ORIGINS` env var (comma-separated; default
`http://localhost:3000`), without credentials: the API uses no cookies.
Interactive docs: `/docs` (FastAPI Swagger).

## Errors

Every error the API writes is `{"detail": "…", "code": "…"}`. Branch on `code`; `detail` is a
human-readable message and may change.

| Status | `code` | When |
| ------ | ------ | ---- |
| 404 | `song_not_found` | `/game/start/{id}`, `/game/guess/{id}` or `/game/guesses/{id}` on a song that doesn't exist |
| 404 | `no_songs` | `/songs/random` on an unseeded database |
| 422 | `invalid_guess` | The guess isn't one valid piece (see the guess rules below) |
| 422 | `unknown_word` | A valid guess that isn't in the vocabulary: `"xyzzy" isn't a word we know.` |
| 500 | `missing_embedding` | The guess is in the vocabulary but has no vector (an unfinished seed) |
| 500 | `internal_error` | Anything unexpected: `detail` is always `Something went wrong.` |

The one exception: **FastAPI's own request validation** (e.g. a threshold outside `0`–`1`)
returns its standard `422` with `detail` as a list of problems and no `code`.

## `GET /game/start/{song_id}`

Returns the song layout: the title and the lyrics, each as tokens. **Never** includes the text
of word tokens — only their length.

```json
{
  "song_id": 7,
  "title_tokens": [
    { "token_id": 90, "token_type": "word", "length": 5, "content": null },
    { "token_id": 91, "token_type": "word", "length": 5, "content": null }
  ],
  "tokens": [
    { "token_id": 101, "token_type": "word", "length": 4, "content": null },
    { "token_id": 102, "token_type": "formatting", "length": null, "content": ",\n" }
  ]
}
```

- `token_id` is the `song_tokens.id` DB primary key (globally unique, not a 0-based index).
  It's the key used in guess responses, unique across the title and the lyrics. Order of
  `title_tokens` / `tokens` = title / lyric order (`token_index`).
- Single spaces are **dropped** at tokenising time; the frontend inserts a space between two
  adjacent word tokens. Other whitespace/punctuation (newlines, `", "`) arrives as
  `formatting` tokens with `content`.
- **Apostrophes:** one is part of a word only between two word characters. A contraction
  arrives as word pieces joined by a formatting `'`: `Can't` → word (length 3), formatting
  `"'"`, word (length 1); render it as `___'_`. Each piece is a word in its own right.
  Apostrophes at a word's edge are formatting with their neighbouring whitespace or
  punctuation: `it 'cause` → word, formatting `" '"`, word.
- **Accents:** a lyric word keeps its accents for display (`rosé`, length 4) but is matched
  without them, so the guess `rose` reveals it.
- `song_id` is `songs.id`, our own permanent number for the song, from `data/song_ids.json`. It
  never changes, even on a reseed. It is **not** the `data/songs/<id>.json` /
  `external_song_id` number.
- `title_tokens` follow exactly the same rules as `tokens`. Titles are tokenised as stored,
  version suffixes such as `(Taylor’s version)` included.
- `404` `song_not_found` if the song doesn't exist.

## `GET /game/guess/{song_id}?guess=<word>&<thresholds>`

Four optional thresholds, each `0`–`1` (anything else → `422`). The frontend fixes them when a
game starts and sends the same values with every guess.

| Param                    | Applies to | Meaning                      | Default |
| ------------------------ | ---------- | ---------------------------- | ------- |
| `threshold`              | lyrics     | hint when similarity ≥ this  | `0.6`   |
| `reveal_threshold`       | lyrics     | reveal when similarity ≥ this | `1`    |
| `title_threshold`        | title      | hint when similarity ≥ this  | `0.6`   |
| `title_reveal_threshold` | title      | reveal when similarity ≥ this | `1`    |

```json
{
  "guess": "need",
  "similarities": [{ "token_id": 104, "similarity": 0.83 }],
  "reveals": [{ "token_id": 110, "content": "want" }]
}
```

- **The guess must be one valid piece.** It's trimmed, lowercased, and `’` / `‘` become `'`;
  it must then match `'?[a-z0-9]+'*`. Anything else returns
  `422 {"detail": "…", "code": "invalid_guess"}`: empty guesses, punctuation (`don't!`),
  spaces, repeated apostrophes (`can''t`), accented letters (`café`, rejected for the MVP)
  and contractions (`can't`: the frontend sends each piece, `can` and `'t`). Trailing
  apostrophes are then dropped; a leading one stays (`'t`, `'cause`).
- `guess` is echoed back **normalised**, as above.
- Both lists cover title **and** lyric tokens; the `token_id` says which, and each token is
  judged by its own section's thresholds.
- `reveals`: word tokens whose normalised word equals the guess or `'` + the guess (every
  occurrence, at any threshold: `t` and `'t` both reveal the `t` of `Can't`), or whose
  similarity ≥ the reveal threshold. A revealed token's `content` is the
  real word, so a near guess on a low reveal threshold shows the lyric, not the guess.
- `similarities`: every other word token with similarity ≥ the hint threshold. A hint
  threshold of `1` turns hints off; a reveal threshold below the hint threshold just leaves
  no hint band. Not deduplicated against earlier guesses — the frontend keeps the best per
  token.
- Checked in this order: an invalid guess → `422 invalid_guess`; a song that doesn't exist →
  `404 song_not_found`; a guess not in the vocabulary (the 200k most common words plus every
  lyric word) → `422 unknown_word`; a vocabulary word with no stored vector →
  `500 missing_embedding`.

## `POST /game/guesses/{song_id}`

Scores 1–500 guesses in one request, for loading a saved game. It changes nothing. The thresholds are
the single guess's, with the same defaults.

```json
{
  "guesses": ["need", "xqzzy"],
  "threshold": 0.6,
  "reveal_threshold": 1,
  "title_threshold": 0.6,
  "title_reveal_threshold": 1
}
```

`200`, with one result per guess, in the order sent:

```json
{
  "results": [
    {
      "guess": "need",
      "similarities": [{ "token_id": 104, "similarity": 0.83 }],
      "reveals": [{ "token_id": 110, "content": "want" }]
    },
    {
      "guess": "xqzzy",
      "error": { "code": "unknown_word", "detail": "\"xqzzy\" isn't a word we know." }
    }
  ]
}
```

- A result is exactly what `GET /game/guess` returns for that guess. Nothing is deduplicated between
  guesses: two that reveal the same token both list it.
- A guess that can't be scored has an `error` instead (`invalid_guess`, `unknown_word` or
  `missing_embedding`) and doesn't affect the rest. Its `guess` is normalised, except an invalid one,
  which comes back as sent.
- Errors for the whole request: `404 song_not_found`, and FastAPI's own `422` for no guesses, more than
  500, or a threshold outside `0`–`1`.

## `GET /songs/random`

```json
{ "song_id": 42 }
```

- A random song that exists, for the app's random button. Sent with
  `Cache-Control: no-store`: every call can differ.
- `404` `no_songs` if the database has no songs.

## `GET /songs/daily`

```json
{ "song_id": 42, "date": "2027-01-01" }
```

- Today's song, the same for everyone. `date` is today in UTC: the song changes at midnight UTC.
- Start it like any other song, with `/game/start/{song_id}`.
- Sent with `Cache-Control: no-store`, so an old answer isn't reused after midnight.

## Health

`GET /health/` → `{"msg": "success"}` · `GET /health/db` → `{"database": 1}`

`GET /health/vocabulary` → `{"words": 200070, "embedded": 200070, "missing": []}`. `missing`
lists words without a vector, at most 50 (the counts show the full gap). It's empty when
healthy; otherwise `make embed-words` didn't finish. The status is `200` either way, so a
post-deploy check must look at `missing`.

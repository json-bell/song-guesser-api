# API contract

Single source of truth for the HTTP interface between this API and `song-guesser-app`.
Update this in the same change as any router/schema change. Source: `app/features/*/router.py`
and `app/features/game/schemas.py`.

Base URL: local dev `http://localhost:8000` (frontend reads it from `NEXT_PUBLIC_API_URL`).
CORS allows only `http://localhost:3000` (`app/main.py`) — deployed frontends need adding there.
Interactive docs: `/docs` (FastAPI Swagger).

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
- `song_id` is `songs.id`, the DB key assigned at seed time in file-read order. It is **not**
  the `data/songs/<id>.json` / `external_song_id` number, and can change on a reseed.
- `title_tokens` follow exactly the same rules as `tokens`. Titles are tokenised as stored,
  version suffixes such as `(Taylor’s version)` included.
- `404 {"detail": "Song with ID … not found."}` if the song doesn't exist.

## `GET /game/guess/{song_id}?guess=<word>&threshold=<float>`

`threshold` is optional (default `0.60`).

```json
{
  "guess": "need",
  "similarities": [{ "token_id": 104, "similarity": 0.83 }],
  "reveals": [{ "token_id": 110, "content": "want" }]
}
```

- `guess` is echoed back **normalised** (lowercased, non `[a-z0-9']` stripped).
- Both lists cover title **and** lyric tokens; the `token_id` says which. Title and lyric
  tokens currently use the same thresholds.
- `reveals`: word tokens whose normalised word equals the guess (every occurrence), or whose
  similarity ≥ reveal threshold (currently `1`, so effectively exact matches only).
- `similarities`: every other word token with `threshold ≤ similarity < 1`. Not deduplicated
  against earlier guesses — the frontend keeps the best per token.
- A song id with no tokens returns empty lists, not 404.

## Health

`GET /health/` → `{"msg": "success"}` · `GET /health/db` → `{"database": 1}` ·
`GET /health/embedder` → `{"status", "embedding_dim", "model"}` or 503.

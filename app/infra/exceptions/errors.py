class DomainError(Exception):
    """An error the API reports on purpose. Each subclass sets its HTTP status and a stable
    `code` the app can branch on; one handler turns any of them into
    `{"detail": message, "code": code}`, so a new error is just a new subclass."""

    status_code = 500
    code = "internal_error"


class SongNotFoundError(DomainError):
    """Raised when a requested song does not exist in the database."""

    status_code = 404
    code = "song_not_found"

    def __init__(self, song_id: int):
        self.song_id = song_id
        super().__init__(f"Song with ID {song_id} not found.")


class NoSongsError(DomainError):
    """Raised when a random song is asked for but the database has none (not seeded)."""

    status_code = 404
    code = "no_songs"

    def __init__(self) -> None:
        super().__init__("There are no songs to pick from.")


class InvalidGuessError(DomainError):
    """Raised when a guess isn't one valid piece: anything but letters, digits and
    apostrophes (`don't!`, `café`, `can't stop`), repeated apostrophes, or a contraction
    (`can't`) that the frontend should have split into its pieces (`can`, `'t`)."""

    status_code = 422
    code = "invalid_guess"

    def __init__(self, guess: str):
        self.guess = guess
        super().__init__(
            f'"{guess}" isn\'t a valid guess: use one word made of letters, numbers '
            "and apostrophes."
        )


class UnknownWordError(DomainError):
    """Raised when a valid guess isn't in the vocabulary (the 200k most common words plus
    every lyric word), so it can't be scored."""

    status_code = 422
    code = "unknown_word"

    def __init__(self, guess: str):
        self.guess = guess
        super().__init__(f'"{guess}" isn\'t a word we know.')


class MissingEmbeddingError(DomainError):
    """Raised when a guessed word is in the vocabulary but has no vector: the seeding's
    `make embed-words` step didn't finish."""

    status_code = 500
    code = "missing_embedding"

    def __init__(self, word: str):
        self.word = word
        super().__init__(
            f'Vocabulary word "{word}" has no embedding: run `make embed-words`.'
        )

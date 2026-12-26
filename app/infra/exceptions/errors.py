class SongNotFoundError(Exception):
    """Raised when a requested song does not exist in the database."""

    def __init__(self, song_id: int):
        self.song_id = song_id
        super().__init__(f"Song with ID {song_id} not found.")


class MissingEmbeddingError(Exception):
    """Raised when a guessed word is in the vocabulary but has no vector: the seeding's
    `make embed-words` step didn't finish. Unhandled for now, so it's a 500; 015 gives it
    the code `missing_embedding`."""

    def __init__(self, word: str):
        self.word = word
        super().__init__(
            f'Vocabulary word "{word}" has no embedding: run `make embed-words`.'
        )


class InvalidGuessError(Exception):
    """Raised when a guess isn't one valid piece: anything but letters, digits and
    apostrophes (`don't!`, `café`, `can't stop`), repeated apostrophes, or a contraction
    (`can't`) that the frontend should have split into its pieces (`can`, `'t`)."""

    code = "invalid_guess"

    def __init__(self, guess: str):
        self.guess = guess
        super().__init__(
            f'"{guess}" isn\'t a valid guess: use one word made of letters, numbers '
            "and apostrophes."
        )

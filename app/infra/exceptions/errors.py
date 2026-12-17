class SongNotFoundError(Exception):
    """Raised when a requested song does not exist in the database."""

    def __init__(self, song_id: int):
        self.song_id = song_id
        super().__init__(f"Song with ID {song_id} not found.")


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

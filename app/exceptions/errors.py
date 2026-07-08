class SongNotFoundError(Exception):
    """Raised when a requested song does not exist in the database."""

    def __init__(self, song_id: int):
        self.song_id = song_id
        super().__init__(f"Song with ID {song_id} not found.")

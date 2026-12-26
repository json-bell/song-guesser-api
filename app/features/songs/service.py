from sqlalchemy import text
from sqlalchemy.orm import Session

from app.infra.exceptions.errors import NoSongsError

from .schemas import RandomSongResponse


def pick_random_song(db: Session) -> RandomSongResponse:
    # `ORDER BY random()` scans every row: fine at a few hundred songs.
    song_id = db.execute(
        text("SELECT id FROM songs ORDER BY random() LIMIT 1")
    ).scalar_one_or_none()
    if song_id is None:
        raise NoSongsError()
    return RandomSongResponse(song_id=song_id)

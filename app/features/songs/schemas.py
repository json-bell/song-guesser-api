from datetime import date

from pydantic import BaseModel


class RandomSongResponse(BaseModel):
    song_id: int


class DailySongResponse(BaseModel):
    song_id: int
    # The UTC day it's the song for
    date: date

from pydantic import BaseModel


class RandomSongResponse(BaseModel):
    song_id: int

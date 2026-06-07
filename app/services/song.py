import json


class Song:
    def __init__(self, song_id):
        self.song_id = song_id

    @property
    def tokens(self):
        file_path = f"./app/data/parsed-songs/{self.song_id}.json"
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

            return data["tokens"]

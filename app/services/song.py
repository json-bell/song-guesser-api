import json
from app.services.tokens import Token, TokenFactory
from typing import List
import re


class Song:
    def __init__(self, song_id):
        self.song_id = song_id

    @property
    def tokens(self) -> List[Token]:
        file_path = f"./app/data/parsed-songs/{self.song_id}.json"
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

            return [TokenFactory.from_dict(t) for t in data["tokens"]]

    @property
    def title(self) -> str:
        file_path = f"./app/data/raw-songs/{self.song_id}.json"
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

            return data["song_title"]

    @property
    def title_tokens(self) -> List[dict]:
        words = re.findall(r"\w+", self.title)
        return [
            {"tokenId": id, "len": len(w), "type": "titleWord"}
            for id, w in enumerate(words)
        ]

    def get_layout_dict(self):

        tokens = [t.to_layout_dict() for t in self.tokens]
        return {
            "songId": self.song_id,
            "tokens": tokens,
            "titleTokens": self.title_tokens,
        }

from typing import List, Literal, Any
from enum import Enum, unique
import re
from dataclasses import dataclass
from app.services.embed_service import EmbedService
import json

type Embedding = List[float]


@unique
class TokenType(str, Enum):
    WORD = "word"
    FORMATTING = "formatting"


@dataclass
class WordToken:
    id: int
    text: str
    normalised: str
    embedding: Embedding
    type: Literal[TokenType.WORD] = TokenType.WORD

    @classmethod
    def fromText(cls, id, text, embedder: EmbedService) -> "WordToken":
        normalised = WordMapper.normalise(text)
        embedding = embedder.embed_text(normalised)

        return cls(id, text, normalised, embedding)

    def to_dict(self):
        return {
            "id": self.id,
            "text": self.text,
            "normalised": self.normalised,
            "embedding": self.embedding,
            "type": self.type,
        }

    def to_layout_dict(self):
        return {"tokenId": self.id, "type": TokenType.WORD, "len": len(self.text)}


@dataclass
class FormatToken:
    id: int
    text: str
    type: Literal[TokenType.FORMATTING] = TokenType.FORMATTING

    def to_dict(self):
        return {
            "id": self.id,
            "text": self.text,
            "type": self.type,
        }

    def to_layout_dict(self):
        return self.to_dict()


type Token = WordToken | FormatToken


class TokenFactory:
    def __init__(self, embedder: EmbedService):
        self.embedder = embedder

    def fromText(self, id: int, text: str) -> Token:
        if not WordMapper.isWord(text):
            return FormatToken(id, text)
        else:
            return WordToken.fromText(id, text, self.embedder)

    @staticmethod
    def from_dict(dict: dict[str, Any]):
        if dict["type"] == TokenType.WORD:
            return WordToken(**dict)

        return FormatToken(**dict)


class WordMapper:
    @staticmethod
    def normalise(input: str) -> str:
        return input.lower()

    @staticmethod
    def isWord(input: str) -> bool:
        return re.search("[a-zA-Z0-9]", input) is not None


class LyricConverter:
    def __init__(self, embedder: EmbedService):
        self.embedder = embedder

    def lyrics_to_tokens(self, lyricsString: str) -> List[Token]:

        rawTokens = re.findall(r"[A-Za-z0-9']+|[^A-Za-z0-9']+", lyricsString)

        tokenFactory = TokenFactory(self.embedder)

        tokens: List[Token] = [
            tokenFactory.fromText(id, text)
            for id, text in enumerate(rawTokens)
            if text != " "
        ]

        return tokens

    def song_id_to_tokens(self, song_id: int) -> List[Token]:
        file_path = f"./app/data/raw-songs/{song_id}.json"
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            lyrics: str = data["lyrics"]

            # return lyrics

            return self.lyrics_to_tokens(lyrics)

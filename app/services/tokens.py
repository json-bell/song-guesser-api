from typing import List, Literal, Any
from enum import Enum, unique
from dataclasses import dataclass
from app.services.words import WordMapper


@unique
class TokenType(str, Enum):
    WORD = "word"
    FORMATTING = "formatting"


@dataclass
class WordToken:
    token_index: int
    text: str
    normalised: str
    type: Literal[TokenType.WORD] = TokenType.WORD

    @classmethod
    def fromText(cls, token_index, text) -> "WordToken":
        normalised = WordMapper.normalise(text)

        return cls(token_index, text, normalised)

    def to_dict(self):
        return {
            "token_index": self.token_index,
            "text": self.text,
            "normalised": self.normalised,
            "type": self.type,
        }

    def to_layout_dict(self):
        return {
            "token_index": self.token_index,
            "type": TokenType.WORD,
            "len": len(self.text),
        }


@dataclass
class FormatToken:
    token_index: int
    text: str
    type: Literal[TokenType.FORMATTING] = TokenType.FORMATTING

    def to_dict(self):
        return {
            "token_index": self.token_index,
            "text": self.text,
            "type": self.type,
        }

    def to_layout_dict(self):
        return self.to_dict()


type Token = WordToken | FormatToken


class TokenFactory:
    @staticmethod
    def fromText(token_index: int, text: str) -> Token:
        if not WordMapper.isWord(text):
            return FormatToken(token_index, text)
        else:
            return WordToken.fromText(token_index, text)

    @staticmethod
    def lyrics_to_tokens(text: str) -> List[Token]:
        rawTokens = WordMapper.split_text(text)

        tokens: List[Token] = [
            TokenFactory.fromText(token_index, text)
            for token_index, text in enumerate(rawTokens)
        ]

        return tokens

    @staticmethod
    def from_dict(dict: dict[str, Any]):
        if dict["type"] == TokenType.WORD:
            return WordToken(**dict)

        return FormatToken(**dict)

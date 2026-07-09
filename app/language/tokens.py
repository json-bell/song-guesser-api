from typing import List, Any, Literal
from enum import Enum, unique
from dataclasses import dataclass
from app.language.words import normalise, is_word, split_text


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
    def from_text(cls, token_index, text) -> "WordToken":
        normalised = normalise(text)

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


class Tokeniser:
    @staticmethod
    def from_text(token_index: int, text: str) -> Token:
        if not is_word(text):
            return FormatToken(token_index, text)
        else:
            return WordToken.from_text(token_index, text)

    @staticmethod
    def tokenise_lyrics(text: str) -> List[Token]:
        rawTokens = split_text(text)

        tokens: List[Token] = [
            Tokeniser.from_text(token_index, text)
            for token_index, text in enumerate(rawTokens)
        ]

        return tokens

    @staticmethod
    def from_dict(dict: dict[str, Any]):
        if dict["type"] == TokenType.WORD:
            return WordToken(**dict)

        return FormatToken(**dict)

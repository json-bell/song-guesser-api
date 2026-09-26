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
    content: str
    normalised: str
    type: Literal[TokenType.WORD] = TokenType.WORD

    @classmethod
    def from_text(cls, token_index, content) -> "WordToken":
        normalised = normalise(content)

        return cls(token_index, content, normalised)

    def to_dict(self):
        return {
            "token_index": self.token_index,
            "content": self.content,
            "normalised": self.normalised,
            "type": self.type,
        }

    def to_layout_dict(self):
        return {
            "token_index": self.token_index,
            "type": TokenType.WORD,
            "length": len(self.content),
        }


@dataclass
class FormatToken:
    token_index: int
    content: str
    type: Literal[TokenType.FORMATTING] = TokenType.FORMATTING

    def to_dict(self):
        return {
            "token_index": self.token_index,
            "content": self.content,
            "type": self.type,
        }

    def to_layout_dict(self):
        return self.to_dict()


type Token = WordToken | FormatToken


class Tokeniser:
    @staticmethod
    def from_text(token_index: int, content: str) -> Token:
        if not is_word(content):
            return FormatToken(token_index, content)
        else:
            return WordToken.from_text(token_index, content)

    @staticmethod
    def tokenise_lyrics(lyrics: str) -> List[Token]:
        rawTokens = split_text(lyrics)

        tokens: List[Token] = [
            Tokeniser.from_text(token_index, content)
            for token_index, content in enumerate(rawTokens)
        ]

        return tokens

    @staticmethod
    def from_dict(dict: dict[str, Any]):
        if dict["type"] == TokenType.WORD:
            return WordToken(**dict)

        return FormatToken(**dict)

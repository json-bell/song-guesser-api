import re
from typing import List


class WordMapper:
    # Alphanumeric + apostrophes

    WORD_CHARS = r"A-Za-z0-9'"

    WORD_PATTERN = re.compile(rf"[{WORD_CHARS}]+")
    TOKEN_PATTERN = re.compile(rf"[{WORD_CHARS}]+|[^{WORD_CHARS}]+")

    @staticmethod
    def normalise(text_input: str) -> str:
        return re.sub(r"[^a-z0-9']", "", text_input.lower())

    @classmethod
    def isWord(cls, text_input: str) -> bool:
        return cls.WORD_PATTERN.fullmatch(text_input) is not None

    @classmethod
    def split_text(cls, text: str) -> List[str]:
        raw = cls.TOKEN_PATTERN.findall(text)
        # Extract spaces since we can infer their existence from adjacent words & reduce sizes by a factor
        return [t for t in raw if t != "" and t != " "]

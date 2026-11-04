import re
from typing import List


# Alphanumeric + apostrophes
WORD_CHARS = r"A-Za-z0-9'"

WORD_PATTERN = re.compile(rf"[{WORD_CHARS}]+")
TOKEN_PATTERN = re.compile(rf"[{WORD_CHARS}]+|[^{WORD_CHARS}]+")


# The lyrics API escapes some apostrophes (`Can\'t`) and uses curly ones in titles
# (`Taylor’s`). Neither is a word character, so both would split a word in two.
APOSTROPHE_VARIANTS = ("\\'", "’")


def clean_text(text: str) -> str:
    """Fix source text before tokenising, so every apostrophe is a plain `'`."""
    for variant in APOSTROPHE_VARIANTS:
        text = text.replace(variant, "'")
    return text


def normalise(text_input: str) -> str:
    return re.sub(r"[^a-z0-9']", "", text_input.lower())


def is_word(text_input: str) -> bool:
    return WORD_PATTERN.fullmatch(text_input) is not None


def split_text(text: str) -> List[str]:
    raw = TOKEN_PATTERN.findall(text)
    # Extract spaces since we can infer their existence from adjacent words & reduce sizes by a factor
    return [t for t in raw if t != "" and t != " "]

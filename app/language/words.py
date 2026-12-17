import re
from typing import List


# An apostrophe is part of a word only with a word character on both sides (`can't`).
# Any other apostrophe (`'cause`, `nothin'`, quote marks) falls into a formatting run.
WORD_PATTERN = re.compile(r"[A-Za-z0-9]+(?:'[A-Za-z0-9]+)*")
TOKEN_PATTERN = re.compile(
    rf"{WORD_PATTERN.pattern}|(?:(?!{WORD_PATTERN.pattern}).)+", re.S
)

# Splits a word before each inside apostrophe, so later pieces keep their `'`.
PIECE_BOUNDARY = re.compile(r"(?<=[A-Za-z0-9])(?='[A-Za-z0-9])")


# The lyrics API escapes some apostrophes (`Can\'t`) and uses curly ones in titles
# (`Taylor’s`). Neither is a word character, so both would split a word in two.
APOSTROPHE_VARIANTS = ("\\'", "’")


def clean_text(text: str) -> str:
    """Fix source text before tokenising, so every apostrophe is a plain `'`."""
    for variant in APOSTROPHE_VARIANTS:
        text = text.replace(variant, "'")
    return text


def normalise(text_input: str) -> str:
    """One word or piece → its key. Trailing apostrophes go (fastText never trained them);
    a leading one stays (`'t`, `'cause`)."""
    return re.sub(r"[^a-z0-9']", "", text_input.lower()).rstrip("'")


def is_word(text_input: str) -> bool:
    return WORD_PATTERN.fullmatch(text_input) is not None


def split_word(word: str) -> List[str]:
    """`Can't` → `Can`, `'t`: contractions split the way fastText learned them."""
    return PIECE_BOUNDARY.split(word)


def split_text(text: str) -> List[str]:
    raw = TOKEN_PATTERN.findall(text)
    # Extract spaces since we can infer their existence from adjacent words & reduce sizes by a factor
    return [t for t in raw if t != "" and t != " "]

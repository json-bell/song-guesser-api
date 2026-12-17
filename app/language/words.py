import re
import unicodedata
from typing import List

# Word characters in lyrics: letters (accented Latin ones included, e.g. `café`) and digits.
WORD_CHAR = r"A-Za-z0-9À-ÖØ-öø-ÿ"

# An apostrophe is part of a word only with a word character on both sides (`can't`).
# Any other apostrophe (`'cause`, `nothin'`, quote marks) falls into a formatting run.
WORD_PATTERN = re.compile(rf"[{WORD_CHAR}]+(?:'[{WORD_CHAR}]+)*")
TOKEN_PATTERN = re.compile(
    rf"{WORD_PATTERN.pattern}|(?:(?!{WORD_PATTERN.pattern}).)+", re.S
)

# Splits a word before each inside apostrophe, so later pieces keep their `'`.
PIECE_BOUNDARY = re.compile(rf"(?<=[{WORD_CHAR}])(?='[{WORD_CHAR}])")

# A valid guess piece, after `clean_guess`. Shared with the app (src/libs/guess.ts): accented
# letters, punctuation, spaces and repeated apostrophes are all rejected for the MVP.
GUESS_PIECE_PATTERN = re.compile(r"'?[a-z0-9]+'*")


# The lyrics API escapes some apostrophes (`Can\'t`) and uses curly ones (`Taylor’s`,
# `‘tis`). None is a word character, so each would split a word in two.
APOSTROPHE_VARIANTS = ("\\'", "’", "‘")


def clean_text(text: str) -> str:
    """Fix source text before tokenising, so every apostrophe is a plain `'`."""
    for variant in APOSTROPHE_VARIANTS:
        text = text.replace(variant, "'")
    return text


def fold(text: str) -> str:
    """Lowercase and strip accents: `Café` → `cafe`."""
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()


def normalise(text_input: str) -> str:
    """One word or piece → its key. Trailing apostrophes go (fastText never trained them);
    a leading one stays (`'t`, `'cause`)."""
    return fold(text_input).rstrip("'")


def is_word(text_input: str) -> bool:
    return WORD_PATTERN.fullmatch(text_input) is not None


def split_word(word: str) -> List[str]:
    """`Can't` → `Can`, `'t`: contractions split the way fastText learned them."""
    return PIECE_BOUNDARY.split(word)


def split_text(text: str) -> List[str]:
    raw = TOKEN_PATTERN.findall(text)
    # Extract spaces since we can infer their existence from adjacent words & reduce sizes by a factor
    return [t for t in raw if t != "" and t != " "]


def clean_guess(guess: str) -> str:
    """Trim, lowercase and plain apostrophes. Accents are left alone, so they fail
    validation rather than being folded."""
    return clean_text(guess).strip().lower()


def is_valid_guess_piece(piece: str) -> bool:
    return GUESS_PIECE_PATTERN.fullmatch(piece) is not None

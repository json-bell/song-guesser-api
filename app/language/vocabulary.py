"""Which words make up the vocabulary, and which fastText spelling each is embedded from.

Pure functions over fastText's word list (most common first), so the seeding scripts can
pass in the real model's list and tests a small one. Reasoning: the workspace's
`docs/planning/vocab-words/`.
"""

from collections.abc import Iterable

from app.language.tokens import Token, WordToken
from app.language.words import clean_text, is_valid_guess_piece, normalise

# How many distinct usable keys `make seed-words` takes from the top of fastText's list.
VOCABULARY_SIZE = 200_000

# A raw spelling (anything not exactly the key: `I`, `Bell`, `café`) is embedded only if it's
# at least this many times as frequent as the key's own spelling; otherwise the key is.
# Keeps `I` for `i` (~16×) but uses `bell` over `Bell` (~2×) and `rose` over `rosé`.
RAW_FORM_MIN_FREQUENCY_RATIO = 5


def word_key(word: str) -> str:
    """A fastText word → its vocabulary key, the same way lyric words are keyed."""
    return normalise(clean_text(word))


def is_usable_key(key: str) -> bool:
    """Whether a guess or a lyric piece can ever produce this key (`love`, `22`, `'t`).

    Shares the guess validation, so the two can't drift apart: keys never end in `'`.
    """
    return is_valid_guess_piece(key)


def common_keys(words: Iterable[str], size: int = VOCABULARY_SIZE) -> list[str]:
    """The first `size` distinct usable keys, walking `words` most common first."""
    keys: dict[str, None] = {}
    for word in words:
        key = word_key(word)
        if key in keys or not is_usable_key(key):
            continue
        keys[key] = None
        if len(keys) == size:
            break
    return list(keys)


def keys_for_tokens(tokens: Iterable[Token]) -> set[str]:
    """The vocabulary keys a song's tokens need: each word token's key, plus the bare `x`
    for each contraction piece `'x`, so a guess `t` is known and can reveal `'t`."""
    keys: set[str] = set()
    for token in tokens:
        if isinstance(token, WordToken):
            keys.add(token.normalised)
            if token.normalised.startswith("'"):
                keys.add(token.normalised.removeprefix("'"))
    return keys


def choose_embedded_forms(
    words_with_counts: Iterable[tuple[str, int]],
    keys: set[str],
    ratio: float = RAW_FORM_MIN_FREQUENCY_RATIO,
) -> dict[str, str]:
    """For each key, the fastText spelling to embed it from.

    Walks the whole list once, noting each key's most common spelling and the count of the
    spelling that is exactly the key. A key fastText doesn't have is embedded from itself
    (fastText builds a vector from its character n-grams).
    """
    most_common: dict[str, tuple[str, int]] = {}
    exact_count: dict[str, int] = {}

    for word, count in words_with_counts:
        key = word_key(word)
        if key not in keys:
            continue
        if key not in most_common:
            most_common[key] = (word, count)
        if word == key and key not in exact_count:
            exact_count[key] = count

    forms: dict[str, str] = {}
    for key in keys:
        if key not in most_common:
            forms[key] = key
            continue
        common_form, common_count = most_common[key]
        if key not in exact_count:
            forms[key] = common_form
        elif common_count >= ratio * exact_count[key]:
            forms[key] = common_form
        else:
            forms[key] = key
    return forms

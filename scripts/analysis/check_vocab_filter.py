"""One-off check: how much of fastText's word list can't become a usable vocabulary key?

A key is usable if a guess piece or a lyric piece can produce it: `'?[a-z0-9]+`. This walks
the model's word list (most common first), normalises each word the way lyric keys are
normalised, and reports what filtering to usable keys would remove, how far down the list
200k usable keys reach, and which lyric keys aren't in the model's dictionary at all.

Loads the 7GB model: stop the API server first. Run: `python -m scripts.analysis.check_vocab_filter`.
Writes the report to stdout and to `reports/vocab-filter.txt` (gitignored).
"""

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import fasttext  # type: ignore[import-untyped]

from app.language.tokens import Tokeniser, WordToken
from app.language.words import clean_text, normalise

MODEL_PATH = Path("models", "cc.en.300.bin")
SONGS_DIR = Path("data", "songs")
REPORT_PATH = Path("reports", "vocab-filter.txt")
VOCABULARY_SIZE = 200_000
EXAMPLES_PER_CATEGORY = 25

USABLE_KEY = re.compile(r"'?[a-z0-9]+")


def categorise(key: str) -> str:
    """Why an unusable key is unusable (first matching reason)."""
    if key == "":
        return "empty after normalising (only apostrophes)"
    if re.fullmatch(r"[a-z0-9]+(?:'[a-z0-9]+)+", key.lstrip("'")):
        return "contraction kept whole (can't)"
    if "-" in key and re.fullmatch(r"[a-z0-9'-]+", key):
        return "hyphenated (well-known)"
    if re.search(r"https?|www\.|\.com|/", key):
        return "url or path"
    if not re.search(r"[a-z0-9]", key):
        return "punctuation or symbols only"
    if any(ord(char) > 127 for char in key):
        return "non-ascii letters left after folding"
    return "other mixed characters"


def lyric_keys() -> set[str]:
    keys: set[str] = set()
    for song_file in SONGS_DIR.glob("*.json"):
        song = json.loads(song_file.read_text(encoding="utf-8"))
        for text in (song["song_title"], song["lyrics"]):
            for token in Tokeniser.tokenise_lyrics(clean_text(text)):
                if isinstance(token, WordToken):
                    keys.add(token.normalised)
                    if token.normalised.startswith("'"):
                        keys.add(token.normalised.lstrip("'"))
    return keys


def main() -> None:
    lines: list[str] = []

    def report(line: str = "") -> None:
        print(line)
        lines.append(line)

    print("Loading the model (a minute or more)...")
    model = fasttext.load_model(str(MODEL_PATH))
    words = model.get_words()
    report(f"Model dictionary: {len(words):,} words")

    first_form: dict[str, str] = {}
    unusable_counts: Counter[str] = Counter()
    unusable_examples: dict[str, list[str]] = defaultdict(list)
    model_words_in_top = 0
    usable_in_top = 0
    duplicate_in_top = 0
    rank_at_vocabulary_size: int | None = None
    usable_keys_seen = 0

    for rank, word in enumerate(words, start=1):
        key = normalise(clean_text(word))
        in_top = rank <= VOCABULARY_SIZE
        if in_top:
            model_words_in_top += 1

        if not USABLE_KEY.fullmatch(key):
            if in_top:
                reason = categorise(key)
                unusable_counts[reason] += 1
                if len(unusable_examples[reason]) < EXAMPLES_PER_CATEGORY:
                    unusable_examples[reason].append(f"#{rank} {word!r}")
            continue

        if key in first_form:
            if in_top:
                duplicate_in_top += 1
            continue

        first_form[key] = word
        usable_keys_seen += 1
        if in_top:
            usable_in_top += 1
        if usable_keys_seen == VOCABULARY_SIZE:
            rank_at_vocabulary_size = rank

    unusable_in_top = sum(unusable_counts.values())
    report()
    report(f"== The top {VOCABULARY_SIZE:,} model words ==")
    report(f"Distinct usable keys:        {usable_in_top:,}")
    report(f"Duplicates after folding:    {duplicate_in_top:,} (e.g. The → the)")
    report(
        f"Unusable keys:               {unusable_in_top:,} "
        f"({unusable_in_top / VOCABULARY_SIZE:.1%})"
    )
    for reason, count in unusable_counts.most_common():
        report(f"  {count:>8,}  {reason}")

    report()
    report(f"== Reaching {VOCABULARY_SIZE:,} distinct usable keys ==")
    if rank_at_vocabulary_size:
        report(f"Reached at model word #{rank_at_vocabulary_size:,}")
    else:
        report(
            f"Never reached: only {usable_keys_seen:,} usable keys in the whole list"
        )
    report(f"Usable keys in the whole dictionary: {usable_keys_seen:,}")

    keys = lyric_keys()
    in_dictionary = [key for key in keys if key in first_form]
    missing = sorted(key for key in keys if key not in first_form)
    form_differs = sorted(
        f"{key} → {first_form[key]}" for key in in_dictionary if first_form[key] != key
    )
    report()
    report("== Lyric keys (titles and lyrics, plus the bare x of each 'x) ==")
    report(f"Distinct lyric keys:          {len(keys):,}")
    report(f"Not in the model dictionary:  {len(missing):,} (embedded from subwords)")
    report(f"  {', '.join(missing)}")
    report(f"Embedded form differs from key: {len(form_differs):,}, first 40:")
    report(f"  {', '.join(form_differs[:40])}")

    report()
    report("== Examples of unusable keys, most common first ==")
    for reason, _ in unusable_counts.most_common():
        report(f"-- {reason}")
        report(f"  {', '.join(unusable_examples[reason])}")

    REPORT_PATH.parent.mkdir(exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nWritten to {REPORT_PATH}")


if __name__ == "__main__":
    main()

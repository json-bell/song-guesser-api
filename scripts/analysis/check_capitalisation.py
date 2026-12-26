"""One-off check: how much does choosing the "most common form" to embed matter?

For each key, fastText may hold several forms (`ace`, `Ace`, `ACE`). The current rule embeds
the most common one. This compares it with the lowercase form, where fastText has one and it
differs: their ranks, how similar their two vectors are, and which lyric words each vector is
closest to (in-game hints compare guesses against lyric words).

Loads the 7GB model: stop the API server first. Run:
`python -m scripts.analysis.check_capitalisation`. Writes the report to stdout and to
`reports/capitalisation.txt` (gitignored).
"""

from pathlib import Path

import fasttext  # type: ignore[import-untyped]
import numpy as np

from app.language.words import clean_text, normalise
from scripts.analysis.check_vocab_filter import (
    MODEL_PATH,
    USABLE_KEY,
    VOCABULARY_SIZE,
    lyric_keys,
)

REPORT_PATH = Path("reports", "capitalisation.txt")
NEIGHBOURS = 8
EXAMPLES = [
    "i", "im", "ill", "ace", "angel", "bell", "bill", "blues", "beware", "affairs",
    "america", "abigail", "august", "may", "march", "will", "hope", "grace", "rose", "us",
]  # fmt: skip


def unit(vector: np.ndarray) -> np.ndarray:
    norm = np.linalg.norm(vector)
    return vector / norm if norm else vector


def main() -> None:
    lines: list[str] = []

    def report(line: str = "") -> None:
        print(line)
        lines.append(line)

    print("Loading the model...")
    model = fasttext.load_model(str(MODEL_PATH))
    words = model.get_words()

    # Every form of each usable key, most common first, with its rank.
    forms: dict[str, list[tuple[int, str]]] = {}
    keys_in_order: list[str] = []
    for rank, word in enumerate(words, start=1):
        key = normalise(clean_text(word))
        if not USABLE_KEY.fullmatch(key):
            continue
        if key not in forms:
            forms[key] = []
            keys_in_order.append(key)
        forms[key].append((rank, word))

    def lowercase_form(key: str) -> tuple[int, str] | None:
        return next(((r, w) for r, w in forms[key] if w == w.lower()), None)

    def vector(word: str) -> np.ndarray:
        return unit(model.get_word_vector(word))

    def compare(keys: list[str]) -> list[tuple[str, int, str, int, str, float]]:
        rows = []
        for key in keys:
            if key not in forms:
                continue
            common_rank, common = forms[key][0]
            lower = lowercase_form(key)
            if lower is None or lower[1] == common:
                continue
            similarity = float(vector(common) @ vector(lower[1]))
            rows.append((key, common_rank, common, lower[0], lower[1], similarity))
        return rows

    def spread(rows: list[tuple[str, int, str, int, str, float]]) -> str:
        sims = np.array([row[5] for row in rows])
        if not len(sims):
            return "none"
        quartiles = np.percentile(sims, [10, 25, 50, 75, 90])
        return "similarity p10/p25/median/p75/p90: " + " / ".join(
            f"{q:.2f}" for q in quartiles
        )

    common_keys = keys_in_order[:VOCABULARY_SIZE]
    common_rows = compare(common_keys)
    no_lower = sum(1 for key in common_keys if lowercase_form(key) is None)
    report(f"== The {VOCABULARY_SIZE:,} common keys ==")
    report(
        f"Most common form is lowercase:           {len(common_keys) - len(common_rows) - no_lower:,}"
    )
    report(f"Most common form differs, lowercase exists: {len(common_rows):,}")
    report(f"No lowercase form in fastText at all:    {no_lower:,}")
    report(f"Where they differ, {spread(common_rows)}")

    lyrics = sorted(lyric_keys())
    lyric_rows = sorted(compare(lyrics), key=lambda row: row[5])
    report()
    report("== Lyric keys ==")
    report(
        f"Most common form differs, lowercase exists: {len(lyric_rows):,} of {len(lyrics):,}"
    )
    report(f"Where they differ, {spread(lyric_rows)}")
    report(
        "All of them, least similar first (key: common #rank / lowercase #rank = similarity):"
    )
    for key, common_rank, common, lower_rank, lower, similarity in lyric_rows:
        report(
            f"  {key}: {common} #{common_rank:,} / {lower} #{lower_rank:,} = {similarity:.2f}"
        )

    # Nearest lyric words to each form, among lyric keys embedded by the current rule.
    lyric_in_model = [key for key in lyrics if key in forms]
    matrix = np.stack([vector(forms[key][0][1]) for key in lyric_in_model])

    def nearest(word: str, exclude: str) -> str:
        scores = matrix @ vector(word)
        order = np.argsort(-scores)
        picked = [
            f"{lyric_in_model[i]} {scores[i]:.2f}"
            for i in order
            if lyric_in_model[i] != exclude
        ][:NEIGHBOURS]
        return ", ".join(picked)

    report()
    report("== Nearest lyric words to each form (what hints would follow) ==")
    for key in EXAMPLES:
        if key not in forms:
            report(f"-- {key}: not in fastText")
            continue
        all_forms = ", ".join(f"{w} #{r:,}" for r, w in forms[key][:5])
        report(f"-- {key}: forms {all_forms}")
        shown = {forms[key][0][1]}
        lowercase = lowercase_form(key)
        if lowercase:
            shown.add(lowercase[1])
        for word in sorted(
            shown, key=lambda w: next(r for r, f in forms[key] if f == w)
        ):
            report(f"   {word}: {nearest(word, key)}")

    REPORT_PATH.parent.mkdir(exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nWritten to {REPORT_PATH}")


if __name__ == "__main__":
    main()

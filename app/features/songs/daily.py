"""Which song is the daily one, worked out from the date alone: nothing is stored."""

from dataclasses import dataclass
from datetime import date
from hashlib import sha256


@dataclass(frozen=True)
class DailyRule:
    starts: date
    # Picks from songs 1 to this one, by their permanent IDs (data/song_ids.json).
    last_id: int


# Never edit a rule that has started: it would change today's song and past ones. To add songs,
# put them in the live database first, then add a rule with a future date. Each rule is a new
# shuffle, so starting one when a round ends avoids songs coming back early.
DAILY_RULES = [
    DailyRule(starts=date(2026, 12, 30), last_id=220),
]


def daily_song_id(day: date, rules: list[DailyRule] = DAILY_RULES) -> int:
    started = [rule for rule in rules if rule.starts <= day]
    if not started:
        raise ValueError(f"No daily song rule covers {day}")
    rule = max(started, key=lambda rule: rule.starts)
    round_number, position = divmod((day - rule.starts).days, rule.last_id)
    return _shuffled(rule, round_number)[position]


def _shuffled(rule: DailyRule, round_number: int) -> list[int]:
    # Sorted by a hash because, unlike `random`, it gives the same order in every Python version.
    def score(song_id: int) -> str:
        return sha256(f"{rule.starts}:{round_number}:{song_id}".encode()).hexdigest()

    return sorted(range(1, rule.last_id + 1), key=score)

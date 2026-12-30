from datetime import UTC, date, datetime, timedelta

import pytest

from app.features.songs.daily import DAILY_RULES, DailyRule, daily_song_id
from app.infra.dependencies import current_time
from app.main import app
from scripts.seed_songs import load_song_files


class TestRandomSong:
    def test_picks_an_existing_song(self, client, seeded_song, seeded_accent_song):
        response = client.get("/songs/random")

        assert response.status_code == 200
        assert response.json()["song_id"] in {seeded_song, seeded_accent_song}

    def test_is_never_cached(self, client, seeded_song):
        response = client.get("/songs/random")

        assert response.headers["cache-control"] == "no-store"

    def test_no_songs_is_404(self, client):
        response = client.get("/songs/random")

        assert response.status_code == 404
        assert response.json()["code"] == "no_songs"


def days_from(first: date, count: int) -> list[date]:
    return [first + timedelta(days=offset) for offset in range(count)]


class TestDailySongId:
    RULE = DailyRule(starts=date(2027, 1, 1), last_id=20)

    def test_past_days_keep_their_songs(self):
        # If this fails, a rule or the shuffle changed: players would see a different song.
        # Add a new rule instead of updating these.
        assert {
            str(day): daily_song_id(day)
            for day in [date(2026, 12, 30), date(2027, 1, 1), date(2027, 8, 7)]
        } == {"2026-12-30": 47, "2027-01-01": 155, "2027-08-07": 155}

    def test_each_round_plays_every_song_once_in_a_new_order(self):
        songs = [
            daily_song_id(day, [self.RULE]) for day in days_from(self.RULE.starts, 40)
        ]

        assert sorted(songs[:20]) == list(range(1, 21))
        assert sorted(songs[20:]) == list(range(1, 21))
        assert songs[:20] != songs[20:]

    def test_a_new_rule_changes_no_earlier_day_and_reshuffles(self):
        new_rule = DailyRule(starts=date(2027, 1, 11), last_id=20)
        before = days_from(self.RULE.starts, 10)
        after = days_from(new_rule.starts, 20)

        def songs(days: list[date], rules: list[DailyRule]) -> list[int]:
            return [daily_song_id(day, rules) for day in days]

        # Listed newest first, as the order of the list shouldn't matter
        both = [new_rule, self.RULE]
        assert songs(before, both) == songs(before, [self.RULE])
        assert songs(after, both) != songs(days_from(self.RULE.starts, 20), [self.RULE])
        assert sorted(songs(after, both)) == list(range(1, 21))

    def test_a_day_before_every_rule_is_an_error(self):
        with pytest.raises(ValueError, match="No daily song rule covers 2026-12-31"):
            daily_song_id(date(2026, 12, 31), [self.RULE])

    def test_every_song_a_rule_can_pick_exists(self):
        song_ids = set(load_song_files())

        for rule in DAILY_RULES:
            assert set(range(1, rule.last_id + 1)) <= song_ids


class TestDailySong:
    @pytest.fixture
    def set_time(self):
        def set_time(now: datetime) -> None:
            app.dependency_overrides[current_time] = lambda: now

        yield set_time
        app.dependency_overrides.pop(current_time, None)

    def test_returns_todays_song_and_utc_date(self, client):
        before = datetime.now(UTC).date()
        body = client.get("/songs/daily").json()
        after = datetime.now(UTC).date()

        # Two dates only if midnight passes during the test
        assert body["date"] in {str(before), str(after)}
        assert body["song_id"] == daily_song_id(date.fromisoformat(body["date"]))

    def test_changes_at_midnight_utc(self, client, set_time):
        set_time(datetime(2027, 1, 1, 23, 59, 59, tzinfo=UTC))
        first = client.get("/songs/daily").json()
        set_time(datetime(2027, 1, 2, tzinfo=UTC))
        second = client.get("/songs/daily").json()

        assert (first["date"], second["date"]) == ("2027-01-01", "2027-01-02")
        assert first["song_id"] != second["song_id"]

    def test_is_never_cached(self, client):
        response = client.get("/songs/daily")

        assert response.headers["cache-control"] == "no-store"

import asyncio

import httpx
import pytest
from sqlalchemy import event, text

from app.features.game.schemas import Thresholds
from app.features.game.service import find_close_tokens
from app.infra.db import engine
from app.main import app


def word(token_id: int, length: int) -> dict:
    return {
        "token_id": token_id,
        "token_type": "word",
        "length": length,
        "content": None,
    }


def formatting(token_id: int, content: str) -> dict:
    return {
        "token_id": token_id,
        "token_type": "formatting",
        "length": None,
        "content": content,
    }


class TestStartGame:
    def test_returns_layout_without_spaces(self, client, seeded_song):
        response = client.get(f"/game/start/{seeded_song}")

        assert response.status_code == 200
        assert response.json() == {
            "song_id": 1,
            "title_tokens": [word(5, 5), word(6, 5)],
            "tokens": [word(1, 5), word(2, 5), word(3, 3), word(4, 5)],
        }

    def test_preserves_non_space_formatting(self, client, seeded_formatted_song):
        response = client.get(f"/game/start/{seeded_formatted_song}")

        assert response.status_code == 200
        assert response.json()["tokens"] == [
            word(10, 5),
            formatting(11, ", "),
            word(12, 5),
            formatting(13, "\n"),
            word(14, 3),
            word(15, 4),
        ]

    def test_title_keeps_its_formatting(self, client, seeded_formatted_song):
        response = client.get(f"/game/start/{seeded_formatted_song}")

        assert response.json()["title_tokens"] == [
            word(16, 3),
            word(17, 4),
            formatting(18, "!"),
        ]

    def test_never_leaks_hidden_words(self, client, seeded_formatted_song):
        response = client.get(f"/game/start/{seeded_formatted_song}")

        # Lowercased so title-cased title words ("New", "Line") are caught too
        for hidden_word in ["hello", "world", "new", "line"]:
            assert hidden_word not in response.text.lower()

    def test_missing_song_returns_404(self, client):
        response = client.get("/game/start/999")

        assert response.status_code == 404
        assert response.json() == {
            "detail": "Song with ID 999 not found.",
            "code": "song_not_found",
        }

    def test_unexpected_error_still_has_a_code(self, client, monkeypatch):
        def crash(*args, **kwargs):
            raise RuntimeError("database exploded")

        monkeypatch.setattr("app.features.game.service.get_song_structure", crash)

        response = client.get("/game/start/1")

        assert response.status_code == 500
        assert response.json() == {
            "detail": "Something went wrong.",
            "code": "internal_error",
        }


class TestGuess:
    def test_exact_match_is_revealed(self, client, seeded_song):
        response = client.get(f"/game/guess/{seeded_song}", params={"guess": "hello"})

        assert response.status_code == 200
        assert response.json() == {
            "guess": "hello",
            "similarities": [],
            "reveals": [{"token_id": 1, "content": "hello"}],
        }

    def test_guess_is_normalised(self, client, seeded_song):
        response = client.get(f"/game/guess/{seeded_song}", params={"guess": " Hello "})

        data = response.json()
        assert data["guess"] == "hello"
        assert data["reveals"] == [{"token_id": 1, "content": "hello"}]

    def test_close_guess_returns_similarity(self, client, seeded_song):
        response = client.get(f"/game/guess/{seeded_song}", params={"guess": "hi"})

        data = response.json()
        assert data["reveals"] == []
        assert len(data["similarities"]) == 1
        assert data["similarities"][0]["token_id"] == 1
        assert data["similarities"][0]["similarity"] == pytest.approx(0.8)

    def test_threshold_filters_similarities(self, client, seeded_song):
        response = client.get(
            f"/game/guess/{seeded_song}", params={"guess": "hi", "threshold": 0.9}
        )

        assert response.json()["similarities"] == []

    def test_unknown_guess_is_rejected(self, client, seeded_song):
        response = client.get(f"/game/guess/{seeded_song}", params={"guess": "zebra"})

        assert response.status_code == 422
        assert response.json() == {
            "detail": '"zebra" isn\'t a word we know.',
            "code": "unknown_word",
        }

    def test_guess_on_a_missing_song_is_404(self, client, seeded_song):
        response = client.get("/game/guess/999", params={"guess": "hello"})

        assert response.status_code == 404
        assert response.json()["code"] == "song_not_found"

    def test_word_without_embedding_is_a_server_error(
        self, client, seeded_song, db_session
    ):
        db_session.execute(
            text("INSERT INTO vocabulary_words (id, normalised) VALUES (99, 'ghost')")
        )
        db_session.commit()

        response = client.get(f"/game/guess/{seeded_song}", params={"guess": "ghost"})

        assert response.status_code == 500
        assert response.json()["code"] == "missing_embedding"

    def test_exact_match_reveals_title_and_lyric_words(self, client, seeded_song):
        response = client.get(f"/game/guess/{seeded_song}", params={"guess": "brave"})

        reveals = sorted(
            response.json()["reveals"], key=lambda reveal: reveal["token_id"]
        )
        assert reveals == [
            {"token_id": 2, "content": "brave"},
            {"token_id": 5, "content": "Brave"},
        ]

    def test_close_guess_hints_title_and_lyric_words(self, client, seeded_song):
        response = client.get(f"/game/guess/{seeded_song}", params={"guess": "bold"})

        data = response.json()
        assert data["reveals"] == []
        assert sorted(match["token_id"] for match in data["similarities"]) == [2, 5]
        for match in data["similarities"]:
            assert match["similarity"] == pytest.approx(0.7)


class TestDifficulty:
    def test_lower_reveal_threshold_reveals_near_guess(self, client, seeded_song):
        # "hi" is 0.8 from "hello". 0.79, not 0.8: some CPUs round the score to 0.79999996
        response = client.get(
            f"/game/guess/{seeded_song}",
            params={"guess": "hi", "reveal_threshold": 0.79},
        )

        data = response.json()
        assert data["similarities"] == []
        assert data["reveals"] == [{"token_id": 1, "content": "hello"}]

    def test_title_and_lyric_thresholds_are_independent(self, client, seeded_song):
        # "bold" is 0.7 from "brave", which is both lyric token 2 and title token 5.
        # 0.69, not 0.7: vectors are stored as 32-bit floats, so 0.7 comes back as 0.6999…
        response = client.get(
            f"/game/guess/{seeded_song}",
            params={"guess": "bold", "reveal_threshold": 0.69},
        )

        data = response.json()
        assert data["reveals"] == [{"token_id": 2, "content": "brave"}]
        assert [match["token_id"] for match in data["similarities"]] == [5]

    def test_similar_threshold_of_1_turns_hints_off(self, client, seeded_song):
        response = client.get(
            f"/game/guess/{seeded_song}",
            params={"guess": "bold", "title_threshold": 1},
        )

        assert [m["token_id"] for m in response.json()["similarities"]] == [2]

    def test_reveal_threshold_below_similar_threshold_still_reveals(
        self, client, seeded_song
    ):
        response = client.get(
            f"/game/guess/{seeded_song}",
            params={"guess": "bold", "threshold": 0.9, "reveal_threshold": 0.5},
        )

        data = response.json()
        assert data["similarities"] == [
            {"token_id": 5, "similarity": pytest.approx(0.7)}
        ]
        assert data["reveals"] == [{"token_id": 2, "content": "brave"}]

    @pytest.mark.parametrize(
        "param",
        ["threshold", "reveal_threshold", "title_threshold", "title_reveal_threshold"],
    )
    @pytest.mark.parametrize("value", [-0.1, 1.5])
    def test_out_of_range_thresholds_are_rejected(
        self, client, seeded_song, param, value
    ):
        response = client.get(
            f"/game/guess/{seeded_song}", params={"guess": "hello", param: value}
        )

        # FastAPI's own validation error, unchanged: a list of problems, no `code`
        assert response.status_code == 422
        assert "code" not in response.json()
        assert isinstance(response.json()["detail"], list)


class TestGuessContractions:
    def guess(self, client, song_id: int, guess: str):
        return client.get(f"/game/guess/{song_id}", params={"guess": guess})

    def test_layout_shows_the_apostrophe(self, client, seeded_contraction_song):
        response = client.get(f"/game/start/{seeded_contraction_song}")

        assert response.json()["tokens"] == [
            word(20, 3),
            formatting(21, "'"),
            word(22, 1),
            formatting(23, " '"),
            word(24, 2),
        ]

    @pytest.mark.parametrize("guess", ["'t", "'T", "’t"])
    def test_piece_reveals_by_its_own_key(self, client, seeded_contraction_song, guess):
        data = self.guess(client, seeded_contraction_song, guess).json()

        assert data["guess"] == "'t"
        assert data["reveals"] == [
            {"token_id": 22, "content": "t"},
            {"token_id": 27, "content": "t"},
        ]

    def test_bare_ending_fills_the_gap(self, client, seeded_contraction_song):
        data = self.guess(client, seeded_contraction_song, "t").json()

        assert data["guess"] == "t"
        assert [reveal["token_id"] for reveal in data["reveals"]] == [22, 27]

    def test_first_piece_reveals_alone(self, client, seeded_contraction_song):
        data = self.guess(client, seeded_contraction_song, "can").json()

        assert data["reveals"] == [
            {"token_id": 20, "content": "can"},
            {"token_id": 25, "content": "Can"},
        ]

    def test_leading_apostrophe_guess_is_its_own_word(
        self, client, seeded_contraction_song
    ):
        # The lyric `'em` shows its `'`, so `em` fills the gap; `'em` doesn't reveal it
        assert (
            self.guess(client, seeded_contraction_song, "'em").json()["reveals"] == []
        )
        assert self.guess(client, seeded_contraction_song, "em").json()["reveals"] == [
            {"token_id": 24, "content": "em"}
        ]

    def test_trailing_apostrophe_is_dropped(self, client, seeded_contraction_song):
        data = self.guess(client, seeded_contraction_song, "em'").json()

        assert data["guess"] == "em"
        assert [reveal["token_id"] for reveal in data["reveals"]] == [24]

    @pytest.mark.parametrize("guess", ["can't", "Can’t", "rock'n'roll"])
    def test_contraction_guess_is_rejected(
        self, client, seeded_contraction_song, guess
    ):
        response = self.guess(client, seeded_contraction_song, guess)

        assert response.status_code == 422
        assert response.json()["code"] == "invalid_guess"


class TestGuessAccents:
    def test_unaccented_guess_reveals_accented_lyric(self, client, seeded_accent_song):
        response = client.get(
            f"/game/guess/{seeded_accent_song}", params={"guess": "rose"}
        )

        assert response.json()["reveals"] == [
            {"token_id": 30, "content": "rosé"},
            {"token_id": 31, "content": "Rosé"},
        ]


class TestSeveralGuesses:
    def test_each_result_matches_the_single_endpoint(self, client, seeded_song):
        guesses = ["bold", "hello", "hi", "world", " Brave "]
        thresholds = {"threshold": 0.65, "title_reveal_threshold": 0.69}

        response = client.post(
            f"/game/guesses/{seeded_song}", json={"guesses": guesses, **thresholds}
        )

        assert response.status_code == 200
        assert response.json()["results"] == [
            client.get(
                f"/game/guess/{seeded_song}", params={"guess": guess, **thresholds}
            ).json()
            for guess in guesses
        ]

    def test_apostrophes_match_the_single_endpoint(
        self, client, seeded_contraction_song
    ):
        # `t` and `'t` both reveal the same token, and each result says so
        guesses = ["t", "'t", "em", "'em", "can"]

        response = client.post(
            f"/game/guesses/{seeded_contraction_song}", json={"guesses": guesses}
        )

        assert response.json()["results"] == [
            client.get(
                f"/game/guess/{seeded_contraction_song}", params={"guess": guess}
            ).json()
            for guess in guesses
        ]

    def test_a_guess_that_fails_doesnt_affect_the_rest(
        self, client, seeded_song, db_session
    ):
        db_session.execute(
            text("INSERT INTO vocabulary_words (id, normalised) VALUES (99, 'ghost')")
        )
        db_session.commit()

        response = client.post(
            f"/game/guesses/{seeded_song}",
            json={"guesses": ["zebra", "hello", "can't", "ghost"]},
        )

        assert response.status_code == 200
        zebra, hello, cant, ghost = response.json()["results"]
        assert zebra == {
            "guess": "zebra",
            "error": {
                "detail": '"zebra" isn\'t a word we know.',
                "code": "unknown_word",
            },
        }
        assert hello["reveals"] == [{"token_id": 1, "content": "hello"}]
        assert (cant["guess"], cant["error"]["code"]) == ("can't", "invalid_guess")
        assert ghost["error"]["code"] == "missing_embedding"

    def test_missing_song_is_404(self, client, seeded_song):
        response = client.post("/game/guesses/999", json={"guesses": ["hello"]})

        assert response.status_code == 404
        assert response.json()["code"] == "song_not_found"

    @pytest.mark.parametrize(
        "body",
        [
            {"guesses": []},
            {"guesses": ["hello"] * 501},
            {"guesses": ["hello"], "threshold": 1.5},
        ],
    )
    def test_a_bad_request_is_rejected(self, client, seeded_song, body):
        response = client.post(f"/game/guesses/{seeded_song}", json=body)

        assert response.status_code == 422


def test_many_requests_at_once_all_finish(seeded_song):
    """They used to deadlock over threads and database connections (ticket 038)."""

    async def send_100() -> list[int]:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
            url = f"/game/guess/{seeded_song}?guess=hello"
            responses = await asyncio.gather(*(c.get(url) for _ in range(100)))
        return [response.status_code for response in responses]

    assert asyncio.run(send_100()) == [200] * 100


class TestSimilarityInSql:
    def test_only_close_tokens_leave_the_database(self, db_session, seeded_song):
        thresholds = {
            "lyrics": Thresholds(match=0.75, reveal=1),
            "title": Thresholds(match=0.75, reveal=1),
        }

        # `hi` is 0.8 from `hello` (lyric token 1) and unrelated to every other word
        close = find_close_tokens(db_session, seeded_song, [5], thresholds)

        assert [(token_id, raw_text) for _, token_id, _, raw_text, _ in close] == [
            (1, "hello")
        ]

    def test_the_lower_threshold_filters(self, db_session, seeded_song):
        # A reveal threshold below the hint threshold still has to come back
        thresholds = {
            "lyrics": Thresholds(match=1, reveal=0.75),
            "title": Thresholds(match=1, reveal=0.75),
        }

        close = find_close_tokens(db_session, seeded_song, [5], thresholds)

        assert [token_id for _, token_id, *_ in close] == [1]

    def test_no_vector_is_returned_to_python(self, client, seeded_song):
        columns: list[str] = []

        def record_columns(conn, cursor, statement, parameters, context, executemany):
            columns.extend(column.name for column in cursor.description or [])

        event.listen(engine, "after_cursor_execute", record_columns)
        try:
            response = client.get(f"/game/guess/{seeded_song}", params={"guess": "hi"})
        finally:
            event.remove(engine, "after_cursor_execute", record_columns)

        assert response.status_code == 200
        assert columns
        assert "embedding" not in columns

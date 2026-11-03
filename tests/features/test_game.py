import pytest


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
        assert response.json() == {"detail": "Song with ID 999 not found."}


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
        response = client.get(f"/game/guess/{seeded_song}", params={"guess": "Hello!"})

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

    def test_unrelated_guess_matches_nothing(self, client, seeded_song):
        response = client.get(f"/game/guess/{seeded_song}", params={"guess": "zebra"})

        data = response.json()
        assert data["similarities"] == []
        assert data["reveals"] == []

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
        response = client.get(
            f"/game/guess/{seeded_song}",
            params={"guess": "hi", "reveal_threshold": 0.8},
        )

        data = response.json()
        assert data["similarities"] == []
        assert data["reveals"] == [{"token_id": 1, "content": "hello"}]

    def test_title_and_lyric_thresholds_are_independent(self, client, seeded_song):
        # "bold" is 0.7 from "brave", which is both lyric token 2 and title token 5
        response = client.get(
            f"/game/guess/{seeded_song}",
            params={"guess": "bold", "reveal_threshold": 0.7},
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

        assert response.status_code == 422

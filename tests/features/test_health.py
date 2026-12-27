from sqlalchemy import text

from app.features.health.service import MAX_MISSING_WORDS


class TestVocabularyHealth:
    def test_nothing_missing_when_every_word_has_a_vector(self, client, seeded_song):
        response = client.get("/health/vocabulary")

        assert response.json() == {"words": 6, "embedded": 6, "missing": []}

    def test_lists_words_without_a_vector(self, client, seeded_song, db_session):
        db_session.execute(
            text("INSERT INTO vocabulary_words (id, normalised) VALUES (99, 'ghost')")
        )
        db_session.commit()

        response = client.get("/health/vocabulary")

        assert response.json() == {"words": 7, "embedded": 6, "missing": ["ghost"]}

    def test_caps_the_list_but_not_the_counts(self, client, db_session):
        word_count = MAX_MISSING_WORDS + 1
        db_session.execute(
            text(
                """
                INSERT INTO vocabulary_words (id, normalised)
                SELECT number, 'word' || number FROM generate_series(1, :count) AS number
                """
            ),
            {"count": word_count},
        )
        db_session.commit()

        body = client.get("/health/vocabulary").json()

        assert body["words"] == word_count
        assert len(body["missing"]) == MAX_MISSING_WORDS

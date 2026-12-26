from sqlalchemy import text


class TestVocabularyHealth:
    def test_counts_words_and_embeddings(self, client, seeded_song, db_session):
        db_session.execute(
            text("INSERT INTO vocabulary_words (id, normalised) VALUES (99, 'ghost')")
        )
        db_session.commit()

        response = client.get("/health/vocabulary")

        assert response.json() == {"words": 7, "embedded": 6}

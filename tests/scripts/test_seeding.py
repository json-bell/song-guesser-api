import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.language.vocabulary import common_keys
from scripts.embed_words import embed_missing_words
from scripts.import_song import import_song
from scripts.vocabulary_store import insert_words
from tests.helpers.embeddings import vector_300


class FakeModel:
    """A tiny fastText: a frequency-ordered word list, and vectors that record the form."""

    def __init__(self, words_with_counts: list[tuple[str, int]]) -> None:
        self._words_with_counts = words_with_counts
        self.embedded: list[str] = []

    def words_with_counts(self) -> list[tuple[str, int]]:
        return self._words_with_counts

    def embed(self, text: str) -> list[float]:
        self.embedded.append(text)
        return vector_300(len(self.embedded) % 290)


def words(db_session: Session) -> set[str]:
    return set(
        db_session.execute(text("SELECT normalised FROM vocabulary_words")).scalars()
    )


def embedded_forms(db_session: Session) -> dict[str, str]:
    rows = db_session.execute(
        text(
            """
            SELECT vocabulary_words.normalised, word_embeddings.embedded_form
            FROM word_embeddings
            JOIN vocabulary_words
                ON vocabulary_words.id = word_embeddings.vocabulary_word_id
            """
        )
    )
    return {key: form for key, form in rows}


class TestSeedWords:
    def test_inserts_common_keys_once(self, db_session):
        keys = common_keys(["the", "The", "well-known", "I", "café"], size=3)

        insert_words(db_session, keys)
        insert_words(db_session, keys)
        db_session.commit()

        assert words(db_session) == {"the", "i", "cafe"}

    def test_inserts_across_batches(self, db_session):
        keys = [f"word{index}" for index in range(2_500)]

        insert_words(db_session, keys)

        assert len(words(db_session)) == 2_500


class TestImportSong:
    def test_adds_missing_words_and_bare_endings(self, db_session):
        insert_words(db_session, ["the"])
        db_session.commit()

        import_song("Can't", "The rosé can't", external_song_id="1")

        assert words(db_session) == {"the", "rose", "can", "'t", "t"}

    def test_links_every_word_token(self, db_session):
        import_song("Can't", "The rosé can't", external_song_id="1")

        unlinked = db_session.execute(
            text(
                """
                SELECT count(*) FROM song_tokens
                WHERE token_type = 'word' AND vocabulary_word_id IS NULL
                """
            )
        ).scalar_one()
        assert unlinked == 0

    def test_stores_tokens_in_order(self, db_session):
        import_song("Can't", "The rosé, can't", external_song_id="1")

        rows = db_session.execute(
            text(
                """
                SELECT token_type, raw_text, word_length
                FROM song_tokens
                WHERE section = 'lyrics'
                ORDER BY token_index
                """
            )
        ).all()
        assert [tuple(row) for row in rows] == [
            ("word", "The", 3),
            ("word", "rosé", 4),
            ("formatting", ", ", None),
            ("word", "can", 3),
            ("formatting", "'", None),
            ("word", "t", 1),
        ]

    def test_adds_no_embeddings(self, db_session):
        import_song("Can't", "The rosé can't", external_song_id="1")

        assert embedded_forms(db_session) == {}


class TestEmbedWords:
    WORDS = [("I", 1600), ("i", 100), ("Bell", 200), ("bell", 100), ("love", 50)]

    def test_embeds_each_word_from_its_chosen_form(self, db_session):
        insert_words(db_session, ["i", "bell", "love", "spiderboy"])

        assert embed_missing_words(db_session, FakeModel(self.WORDS)) == 4
        assert embedded_forms(db_session) == {
            "i": "I",
            "bell": "bell",
            "love": "love",
            "spiderboy": "spiderboy",
        }

    def test_stores_the_vector_it_was_given(self, db_session):
        insert_words(db_session, ["love"])
        embed_missing_words(db_session, FakeModel(self.WORDS))

        stored = db_session.execute(
            text("SELECT embedding FROM word_embeddings")
        ).scalar_one()
        assert list(stored) == pytest.approx(vector_300(1))

    def test_embeds_only_new_words(self, db_session):
        insert_words(db_session, ["i", "bell"])
        embed_missing_words(db_session, FakeModel(self.WORDS))

        insert_words(db_session, ["love"])
        model = FakeModel(self.WORDS)

        assert embed_missing_words(db_session, model) == 1
        assert model.embedded == ["love"]

    def test_second_run_embeds_nothing(self, db_session):
        insert_words(db_session, ["love"])
        embed_missing_words(db_session, FakeModel(self.WORDS))
        model = FakeModel(self.WORDS)

        assert embed_missing_words(db_session, model) == 0
        assert model.embedded == []

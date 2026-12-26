from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.infra.db import SessionLocal, engine
from app.infra.dependencies import get_embed_service
from app.language.embedder import EmbedService
from app.main import app
from tests.helpers.embeddings import similar_vector, vector_300

FAKE_VECTORS = {
    "hello": vector_300(0),
    "world": vector_300(1),
    "brave": vector_300(2),
    "new": vector_300(3),
    "line": vector_300(4),
    "can": vector_300(6),
    "'t": vector_300(7),
    "em": vector_300(8),
    "t": similar_vector(7, 0.74),
    "rose": vector_300(9),
    # Close to "hello" / "brave" but below the reveal threshold of 1
    "hi": similar_vector(0, 0.8),
    "bold": similar_vector(2, 0.7),
}
UNKNOWN_WORD_VECTOR = vector_300(5)


class FakeEmbedder:
    """Deterministic stand-in for fastText, so tests never load the 7GB model."""

    model_name = "fake-test-model"

    def embed(self, text: str) -> list[float]:
        return FAKE_VECTORS.get(text, UNKNOWN_WORD_VECTOR)


@pytest.fixture(scope="session", autouse=True)
def require_test_database() -> None:
    # The fixtures below truncate tables, so refuse to touch anything but a test DB.
    database = engine.url.database or ""
    if not database.endswith("_test"):
        pytest.exit(f"Refusing to run DB tests against '{database}' (expected *_test)")


@pytest.fixture
def db_session() -> Generator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.rollback()
        db.close()


@pytest.fixture(autouse=True)
def clean_database(db_session: Session) -> None:
    db_session.execute(
        text(
            """
            TRUNCATE TABLE song_tokens, word_embeddings, vocabulary_words, songs
            RESTART IDENTITY CASCADE
            """
        )
    )
    db_session.commit()


@pytest.fixture
def client() -> Generator[TestClient]:
    app.dependency_overrides[get_embed_service] = lambda: EmbedService(FakeEmbedder())
    # Not used as a context manager, so the lifespan (which loads fastText) never runs
    yield TestClient(app)
    app.dependency_overrides.clear()


def insert_vocabulary(db_session: Session, words: dict[int, str]) -> None:
    for vocabulary_id, word in words.items():
        db_session.execute(
            text(
                """
                INSERT INTO vocabulary_words (id, normalised) VALUES (:id, :word)
                """
            ),
            {"id": vocabulary_id, "word": word},
        )
        db_session.execute(
            text(
                """
                INSERT INTO word_embeddings (vocabulary_word_id, embedding, embedded_form)
                VALUES (:id, :embedding, :word)
                """
            ),
            {"id": vocabulary_id, "word": word, "embedding": FAKE_VECTORS[word]},
        )


@pytest.fixture
def seeded_song(db_session: Session) -> int:
    """Song 1: 'Brave World' / 'hello brave new world'. Both title words are also lyrics."""
    db_session.execute(
        text(
            """
            INSERT INTO songs (id, external_song_id, title, raw_lyrics)
            VALUES (1, 999, 'Brave World', 'hello brave new world')
            """
        )
    )
    insert_vocabulary(db_session, {1: "hello", 2: "brave", 3: "new", 4: "world"})
    db_session.execute(
        text(
            """
            INSERT INTO song_tokens
                (id, song_id, section, token_index, token_type, raw_text, word_length,
                 vocabulary_word_id)
            VALUES
                (1, 1, 'lyrics', 0, 'word', 'hello', 5, 1),
                (2, 1, 'lyrics', 1, 'word', 'brave', 5, 2),
                (3, 1, 'lyrics', 2, 'word', 'new', 3, 3),
                (4, 1, 'lyrics', 3, 'word', 'world', 5, 4),
                (5, 1, 'title', 0, 'word', 'Brave', 5, 2),
                (6, 1, 'title', 1, 'word', 'World', 5, 4)
            """
        )
    )
    db_session.commit()
    return 1


@pytest.fixture
def seeded_formatted_song(db_session: Session) -> int:
    """Song 2: 'New Line!' / 'hello, world\\nnew line'. Spaces dropped; ', ', '\\n', '!' stay."""
    db_session.execute(
        text(
            """
            INSERT INTO songs (id, external_song_id, title, raw_lyrics)
            VALUES (2, 1000, 'New Line!', :lyrics)
            """
        ),
        {"lyrics": "hello, world\nnew line"},
    )
    insert_vocabulary(db_session, {10: "hello", 11: "world", 12: "new", 13: "line"})
    db_session.execute(
        text(
            """
            INSERT INTO song_tokens
                (id, song_id, section, token_index, token_type, raw_text, word_length,
                 vocabulary_word_id)
            VALUES
                (10, 2, 'lyrics', 0, 'word', 'hello', 5, 10),
                (11, 2, 'lyrics', 1, 'formatting', :comma, NULL, NULL),
                (12, 2, 'lyrics', 2, 'word', 'world', 5, 11),
                (13, 2, 'lyrics', 3, 'formatting', :newline, NULL, NULL),
                (14, 2, 'lyrics', 4, 'word', 'new', 3, 12),
                (15, 2, 'lyrics', 5, 'word', 'line', 4, 13),
                (16, 2, 'title', 0, 'word', 'New', 3, 12),
                (17, 2, 'title', 1, 'word', 'Line', 4, 13),
                (18, 2, 'title', 2, 'formatting', '!', NULL, NULL)
            """
        ),
        {"comma": ", ", "newline": "\n"},
    )
    db_session.commit()
    return 2


@pytest.fixture
def seeded_contraction_song(db_session: Session) -> int:
    """Song 3: "Can't" / "can't 'em". `Can't` is stored as `Can`, `'`, `t` (keyed
    `'t`); the leading apostrophe of `'em` is formatting, so `em` is keyed `em`."""
    db_session.execute(
        text(
            """
            INSERT INTO songs (id, external_song_id, title, raw_lyrics)
            VALUES (3, 1001, :title, :lyrics)
            """
        ),
        {"title": "Can't", "lyrics": "can't 'em"},
    )
    insert_vocabulary(db_session, {20: "can", 21: "'t", 22: "em"})
    db_session.execute(
        text(
            """
            INSERT INTO song_tokens
                (id, song_id, section, token_index, token_type, raw_text, word_length,
                 vocabulary_word_id)
            VALUES
                (20, 3, 'lyrics', 0, 'word', 'can', 3, 20),
                (21, 3, 'lyrics', 1, 'formatting', :apostrophe, NULL, NULL),
                (22, 3, 'lyrics', 2, 'word', 't', 1, 21),
                (23, 3, 'lyrics', 3, 'formatting', :space_apostrophe, NULL, NULL),
                (24, 3, 'lyrics', 4, 'word', 'em', 2, 22),
                (25, 3, 'title', 0, 'word', 'Can', 3, 20),
                (26, 3, 'title', 1, 'formatting', :apostrophe, NULL, NULL),
                (27, 3, 'title', 2, 'word', 't', 1, 21)
            """
        ),
        {"apostrophe": "'", "space_apostrophe": " '"},
    )
    db_session.commit()
    return 3


@pytest.fixture
def seeded_accent_song(db_session: Session) -> int:
    """Song 4: "Rosé" / "rosé". Displayed with its accent, keyed `rose`."""
    db_session.execute(
        text(
            """
            INSERT INTO songs (id, external_song_id, title, raw_lyrics)
            VALUES (4, 1002, 'Rosé', 'rosé')
            """
        )
    )
    insert_vocabulary(db_session, {30: "rose"})
    db_session.execute(
        text(
            """
            INSERT INTO song_tokens
                (id, song_id, section, token_index, token_type, raw_text, word_length,
                 vocabulary_word_id)
            VALUES
                (30, 4, 'lyrics', 0, 'word', 'rosé', 4, 30),
                (31, 4, 'title', 0, 'word', 'Rosé', 4, 30)
            """
        )
    )
    db_session.commit()
    return 4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError


class TestSongTokens:
    def test_word_without_a_vocabulary_link_is_rejected(self, db_session, seeded_song):
        with pytest.raises(IntegrityError, match="word_has_vocabulary_check"):
            db_session.execute(
                text(
                    """
                    INSERT INTO song_tokens
                        (id, song_id, section, token_index, token_type, raw_text,
                         word_length)
                    VALUES (99, :song_id, 'lyrics', 99, 'word', 'ghost', 5)
                    """
                ),
                {"song_id": seeded_song},
            )

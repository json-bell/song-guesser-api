from sqlalchemy import text
from sqlalchemy.orm import Session

from app.infra.db import SessionLocal
from app.language.tokens import Token, TokenType, Tokeniser, WordToken
from app.language.vocabulary import keys_for_tokens
from app.language.words import clean_text
from scripts.vocabulary_store import insert_words, word_ids


def import_song(song_id: int, title: str, lyrics: str, external_song_id: int) -> None:
    """Store a song and its tokens, adding any words it needs to the vocabulary.

    `song_id` is the song's permanent ID, from data/song_ids.json.
    Needs no model: new words get their vectors from `make embed-words`.
    """
    title = clean_text(title)
    lyrics = clean_text(lyrics)
    sections = {
        "title": Tokeniser.tokenise_lyrics(title),
        "lyrics": Tokeniser.tokenise_lyrics(lyrics),
    }
    keys = keys_for_tokens(token for tokens in sections.values() for token in tokens)

    with SessionLocal() as session:
        session.execute(
            text(
                """
                INSERT INTO songs (
                    id,
                    title,
                    raw_lyrics,
                    external_song_id
                )
                VALUES (
                    :song_id,
                    :title,
                    :lyrics,
                    :external_song_id
                );
                """
            ),
            {
                "song_id": song_id,
                "title": title,
                "lyrics": lyrics,
                "external_song_id": external_song_id,
            },
        )

        insert_words(session, keys)
        ids = word_ids(session, keys)
        for section, tokens in sections.items():
            insert_tokens(session, song_id, section, tokens, ids)

        session.commit()


def insert_tokens(
    session: Session,
    song_id: int,
    section: str,
    tokens: list[Token],
    ids: dict[str, int],
) -> None:
    """All of a section's tokens in one multi-row statement."""
    if not tokens:
        return
    session.execute(
        text(
            """
            INSERT INTO song_tokens (
                song_id,
                section,
                token_index,
                token_type,
                raw_text,
                word_length,
                vocabulary_word_id
            )
            SELECT :song_id, :section, *
            FROM unnest(
                CAST(:token_indexes AS integer[]),
                CAST(:token_types AS text[]),
                CAST(:raw_texts AS text[]),
                CAST(:word_lengths AS integer[]),
                CAST(:vocab_ids AS bigint[])
            )
            """
        ),
        {
            "song_id": song_id,
            "section": section,
            "token_indexes": [token.token_index for token in tokens],
            "token_types": [token.type.value for token in tokens],
            "raw_texts": [token.content for token in tokens],
            "word_lengths": [
                len(token.content) if token.type == TokenType.WORD else None
                for token in tokens
            ],
            "vocab_ids": [
                ids[token.normalised] if isinstance(token, WordToken) else None
                for token in tokens
            ],
        },
    )

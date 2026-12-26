from sqlalchemy import text
from sqlalchemy.orm import Session

from app.infra.db import SessionLocal
from app.language.tokens import Token, TokenType, Tokeniser, WordToken
from app.language.vocabulary import keys_for_tokens
from app.language.words import clean_text
from scripts.vocabulary_store import insert_words, word_ids


def import_song(title: str, lyrics: str, external_song_id: str) -> None:
    """Store a song and its tokens, adding any words it needs to the vocabulary.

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
        song_id = session.execute(
            text(
                """
                INSERT INTO songs (
                    title,
                    raw_lyrics,
                    external_song_id
                )
                VALUES (
                    :title,
                    :lyrics,
                    :external_song_id
                )
                ON CONFLICT (external_song_id)
                DO UPDATE SET
                    title = EXCLUDED.title,
                    raw_lyrics = EXCLUDED.raw_lyrics
                RETURNING id;
                """
            ),
            {"title": title, "lyrics": lyrics, "external_song_id": external_song_id},
        ).scalar_one()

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
    for token in tokens:
        vocab_id = ids[token.normalised] if isinstance(token, WordToken) else None

        session.execute(
            text(
                """
                INSERT INTO song_tokens(
                    song_id,
                    section,
                    token_index,
                    token_type,
                    raw_text,
                    word_length,
                    vocabulary_word_id
                )
                VALUES(
                    :song_id,
                    :section,
                    :token_index,
                    :token_type,
                    :raw_text,
                    :word_length,
                    :vocab_id
                )
                """
            ),
            {
                "song_id": song_id,
                "section": section,
                "token_index": token.token_index,
                "token_type": token.type.value,
                "raw_text": token.content,
                "word_length": (
                    len(token.content) if token.type == TokenType.WORD else None
                ),
                "vocab_id": vocab_id,
            },
        )

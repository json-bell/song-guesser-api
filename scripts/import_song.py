from sqlalchemy import text

from app.infra.db import SessionLocal

from sqlalchemy.orm import Session

from app.language.tokens import Token, TokenType, Tokeniser
from app.language.words import clean_text

from app.language.lemmatiser import get_lemma
from app.language.embedder import FastTextEmbedder, EmbedService

EMBED_SERVICE = EmbedService(FastTextEmbedder())


def import_song(title: str, lyrics: str, external_song_id: str) -> None:
    title = clean_text(title)
    lyrics = clean_text(lyrics)

    session = SessionLocal()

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

    insert_tokens(session, song_id, "title", Tokeniser.tokenise_lyrics(title))
    insert_tokens(session, song_id, "lyrics", Tokeniser.tokenise_lyrics(lyrics))

    session.commit()


def insert_tokens(
    session: Session, song_id: int, section: str, tokens: list[Token]
) -> None:
    for token in tokens:
        vocab_id = None

        if token.type == TokenType.WORD:
            vocab_id = session.execute(
                text(
                    """
                    SELECT id
                    FROM vocabulary_words
                    WHERE normalised_word=:word
                    """
                ),
                {
                    "word": token.normalised,
                },
            ).scalar_one_or_none()

            if vocab_id is None:
                lemma = get_lemma(token.normalised)
                lemma_id = session.execute(
                    text("""
                        INSERT INTO lemmas(
                            lemma
                        )
                        VALUES(
                            :lemma
                        )
                        RETURNING id
                    """),
                    {
                        "lemma": lemma,
                    },
                ).scalar_one()

                embedding = EMBED_SERVICE.embed_text(token.normalised)
                vocab_id = session.execute(
                    text("""
                        INSERT INTO vocabulary_words(
                            normalised_word,
                            lemma_id,
                            embedding
                        )
                        VALUES(
                            :word,
                            :lemma_id,
                            :embedding
                        )
                        RETURNING id
                    """),
                    {
                        "word": token.normalised,
                        "lemma_id": lemma_id,
                        "embedding": embedding,
                    },
                ).scalar_one()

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

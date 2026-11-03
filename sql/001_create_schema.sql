CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE songs (
    id BIGSERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    raw_lyrics TEXT NOT NULL,
    external_song_id INTEGER UNIQUE NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE lemmas (
    id BIGSERIAL PRIMARY KEY,
    lemma TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE vocabulary_words (
    id BIGSERIAL PRIMARY KEY,

    normalised_word TEXT NOT NULL UNIQUE,

    lemma_id BIGINT REFERENCES lemmas(id),

    embedding VECTOR(300) NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE song_tokens (
    id BIGSERIAL PRIMARY KEY,

    song_id BIGINT NOT NULL REFERENCES songs(id),

    section TEXT NOT NULL,

    token_index INTEGER NOT NULL,

    token_type TEXT NOT NULL,

    raw_text TEXT NOT NULL,

    word_length INTEGER,

    vocabulary_word_id BIGINT REFERENCES vocabulary_words(id),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT token_type_check
    CHECK (
        token_type IN ('word', 'formatting')
    ),

    CONSTRAINT section_check
    CHECK (
        section IN ('title', 'lyrics')
    ),

    CONSTRAINT unique_song_token
    UNIQUE(song_id, section, token_index)
);

CREATE INDEX idx_song_tokens_song
ON song_tokens(song_id);

CREATE INDEX idx_song_tokens_vocab
ON song_tokens(vocabulary_word_id);

CREATE UNIQUE INDEX idx_vocab_word
ON vocabulary_words(normalised_word);
CREATE EXTENSION IF NOT EXISTS vector;

-- id is ours, from data/song_ids.json: links and saved games rely on it never changing.
CREATE TABLE songs (
    id BIGINT PRIMARY KEY,
    title TEXT NOT NULL,
    raw_lyrics TEXT NOT NULL,
    external_song_id INTEGER UNIQUE NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- "This is a word": every guessable or lyric key. Its vector lives in word_embeddings.
CREATE TABLE vocabulary_words (
    id BIGSERIAL PRIMARY KEY,

    normalised TEXT NOT NULL UNIQUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- "This is its vector": at most one per word (the shared primary key), filled in by
-- `make embed-words`. embedded_form is the fastText spelling the vector came from.
CREATE TABLE word_embeddings (
    vocabulary_word_id BIGINT PRIMARY KEY REFERENCES vocabulary_words(id),

    embedding VECTOR(300) NOT NULL,

    embedded_form TEXT NOT NULL,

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

    -- Only formatting has no word to link to: an unlinked word could never be revealed
    CONSTRAINT word_has_vocabulary_check
    CHECK (
        token_type = 'formatting' OR vocabulary_word_id IS NOT NULL
    ),

    CONSTRAINT unique_song_token
    UNIQUE(song_id, section, token_index)
);

CREATE INDEX idx_song_tokens_song
ON song_tokens(song_id);

CREATE INDEX idx_song_tokens_vocab
ON song_tokens(vocabulary_word_id);

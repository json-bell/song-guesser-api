from app.services.tokens import LyricConverter, TokenType
from app.services.embed_service import EmbedService
from unittest.mock import Mock


class MockEmbedderFactory:
    @staticmethod
    def create(mock_vec=[0.1, 0.2, 0.3, 0.4, 0.5]):
        mock_service = Mock(spec=EmbedService)
        mock_service.embed_text.return_value = mock_vec
        return mock_service


def test_lyrics_to_tokens_phrase():
    mock_embedder = MockEmbedderFactory.create()
    mock_lyrics = "We free the world"
    tokens = LyricConverter(mock_embedder).lyrics_to_tokens(mock_lyrics)

    assert [t.text for t in tokens] == ["We", "free", "the", "world"]


def test_lyrics_to_tokens_punctuation():
    mock_embedder = MockEmbedderFactory.create()
    mock_lyrics = "We're free, you can't stop us!!!! Ever\nEver"
    tokens = LyricConverter(mock_embedder).lyrics_to_tokens(mock_lyrics)
    assert [t.text for t in tokens] == [
        "We're",
        "free",
        ", ",
        "you",
        "can't",
        "stop",
        "us",
        "!!!! ",
        "Ever",
        "\n",
        "Ever",
    ]
    assert [t.normalised for t in tokens if t.type == TokenType.WORD] == [
        "we're",
        "free",
        "you",
        "can't",
        "stop",
        "us",
        "ever",
        "ever",
    ]
    for t in tokens:
        if t.type == TokenType.WORD:
            assert t.embedding == [0.1, 0.2, 0.3, 0.4, 0.5]

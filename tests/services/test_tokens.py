from app.services.tokens import (
    FormatToken,
    TokenFactory,
    TokenType,
    WordToken,
)


class TestWordToken:
    def test_from_text(self):
        token = WordToken.fromText(3, "Hello!")

        assert token.token_index == 3
        assert token.text == "Hello!"
        assert token.normalised == "hello"
        assert token.type == TokenType.WORD

    def test_to_dict(self):
        token = WordToken(1, "Hello", "hello")

        assert token.to_dict() == {
            "token_index": 1,
            "text": "Hello",
            "normalised": "hello",
            "type": TokenType.WORD,
        }

    def test_to_layout_dict(self):
        token = WordToken(2, "hello", "hello")

        assert token.to_layout_dict() == {
            "token_index": 2,
            "type": TokenType.WORD,
            "len": 5,
        }


class TestFormatToken:
    def test_to_dict(self):
        token = FormatToken(4, ", ")

        assert token.to_dict() == {
            "token_index": 4,
            "text": ", ",
            "type": TokenType.FORMATTING,
        }

    def test_to_layout_dict(self):
        token = FormatToken(4, ", ")

        assert token.to_layout_dict() == token.to_dict()


class TestTokenFactory:
    def test_from_text_word(self):
        token = TokenFactory.fromText(0, "Hello")

        assert isinstance(token, WordToken)
        assert token.token_index == 0
        assert token.text == "Hello"
        assert token.normalised == "hello"

    def test_from_text_formatting(self):
        token = TokenFactory.fromText(1, ", ")

        assert isinstance(token, FormatToken)
        assert token.token_index == 1
        assert token.text == ", "

    def test_lyrics_to_tokens_only_words_and_spaces(self):
        tokens = TokenFactory.lyrics_to_tokens("Hello world")

        assert len(tokens) == 2

        assert isinstance(tokens[0], WordToken)
        assert tokens[0].text == "Hello"

        assert isinstance(tokens[1], WordToken)
        assert tokens[1].text == "world"

    def test_lyrics_to_tokens_formatting(self):
        tokens = TokenFactory.lyrics_to_tokens("Hello, world!")

        assert len(tokens) == 4

        assert isinstance(tokens[0], WordToken)
        assert tokens[0].text == "Hello"

        assert isinstance(tokens[1], FormatToken)
        assert tokens[1].text == ", "

        assert isinstance(tokens[2], WordToken)
        assert tokens[2].text == "world"

        assert isinstance(tokens[3], FormatToken)
        assert tokens[3].text == "!"

    def test_lyrics_to_tokens_complex(self):
        tokens = TokenFactory.lyrics_to_tokens("Hello, world! How are you?")

        expected = [
            (WordToken, "Hello"),
            (FormatToken, ", "),
            (WordToken, "world"),
            (FormatToken, "! "),
            (WordToken, "How"),
            (WordToken, "are"),
            (WordToken, "you"),
            (FormatToken, "?"),
        ]

        assert len(tokens) == len(expected)

        for token, (expected_type, expected_text) in zip(tokens, expected):
            assert isinstance(token, expected_type)
            assert token.text == expected_text

    def test_from_dict_word(self):
        original = WordToken(0, "Hello", "hello")

        rebuilt = TokenFactory.from_dict(original.to_dict())

        assert rebuilt == original

    def test_from_dict_format(self):
        original = FormatToken(2, "\n")

        rebuilt = TokenFactory.from_dict(original.to_dict())

        assert rebuilt == original

    def test_lyrics_to_tokens_assigns_sequential_indices(self):
        tokens = TokenFactory.lyrics_to_tokens("Hello, world! How are you?")

        assert [t.token_index for t in tokens] == [0, 1, 2, 3, 4, 5, 6, 7]

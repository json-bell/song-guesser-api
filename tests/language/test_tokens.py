from app.language.tokens import FormatToken, TokenType, WordToken, Tokeniser


class TestWordToken:
    def test_from_text(self):
        token = WordToken.from_text(3, "Hello")

        assert token.token_index == 3
        assert token.content == "Hello"
        assert token.normalised == "hello"
        assert token.type == TokenType.WORD

    def test_to_dict(self):
        token = WordToken(1, "Hello", "hello")

        assert token.to_dict() == {
            "token_index": 1,
            "content": "Hello",
            "normalised": "hello",
            "type": TokenType.WORD,
        }

    def test_to_layout_dict(self):
        token = WordToken(2, "hello", "hello")

        assert token.to_layout_dict() == {
            "token_index": 2,
            "type": TokenType.WORD,
            "length": 5,
        }


class TestFormatToken:
    def test_to_dict(self):
        token = FormatToken(4, ", ")

        assert token.to_dict() == {
            "token_index": 4,
            "content": ", ",
            "type": TokenType.FORMATTING,
        }

    def test_to_layout_dict(self):
        token = FormatToken(4, ", ")

        assert token.to_layout_dict() == token.to_dict()


class TestTokeniser:
    def test_from_text_word(self):
        token = Tokeniser.from_text(0, "Hello")

        assert isinstance(token, WordToken)
        assert token.token_index == 0
        assert token.content == "Hello"
        assert token.normalised == "hello"

    def test_from_text_formatting(self):
        token = Tokeniser.from_text(1, ", ")

        assert isinstance(token, FormatToken)
        assert token.token_index == 1
        assert token.content == ", "

    def test_tokenise_lyrics_only_words_and_spaces(self):
        tokens = Tokeniser.tokenise_lyrics("Hello world")

        assert len(tokens) == 2

        assert isinstance(tokens[0], WordToken)
        assert tokens[0].content == "Hello"

        assert isinstance(tokens[1], WordToken)
        assert tokens[1].content == "world"

    def test_tokenise_lyrics_formatting(self):
        tokens = Tokeniser.tokenise_lyrics("Hello, world!")

        assert len(tokens) == 4

        assert isinstance(tokens[0], WordToken)
        assert tokens[0].content == "Hello"

        assert isinstance(tokens[1], FormatToken)
        assert tokens[1].content == ", "

        assert isinstance(tokens[2], WordToken)
        assert tokens[2].content == "world"

        assert isinstance(tokens[3], FormatToken)
        assert tokens[3].content == "!"

    def test_tokenise_lyrics_complex(self):
        tokens = Tokeniser.tokenise_lyrics("Hello, world! How are you?")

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
            assert token.content == expected_text

    def test_from_dict_word(self):
        original = WordToken(0, "Hello", "hello")

        rebuilt = Tokeniser.from_dict(original.to_dict())

        assert rebuilt == original

    def test_from_dict_format(self):
        original = FormatToken(2, "\n")

        rebuilt = Tokeniser.from_dict(original.to_dict())

        assert rebuilt == original

    def test_tokenise_lyrics_assigns_sequential_indices(self):
        tokens = Tokeniser.tokenise_lyrics("Hello, world! How are you?")

        assert [t.token_index for t in tokens] == [0, 1, 2, 3, 4, 5, 6, 7]


class TestTokeniseContractions:
    @staticmethod
    def summary(text: str) -> list[tuple[str, str] | str]:
        return [
            (t.content, t.normalised) if isinstance(t, WordToken) else t.content
            for t in Tokeniser.tokenise_lyrics(text)
        ]

    def test_contraction_becomes_pieces(self):
        assert self.summary("We Can't Have") == [
            ("We", "we"),
            ("Can", "can"),
            "'",
            ("t", "'t"),
            ("Have", "have"),
        ]

    def test_piece_length_excludes_its_apostrophe(self):
        piece = Tokeniser.tokenise_lyrics("can't")[2]

        assert isinstance(piece, WordToken)
        assert piece.to_layout_dict()["length"] == 1

    def test_edge_apostrophes_are_formatting(self):
        assert self.summary("I did it 'cause I can't") == [
            ("I", "i"),
            ("did", "did"),
            ("it", "it"),
            " '",
            ("cause", "cause"),
            ("I", "i"),
            ("can", "can"),
            "'",
            ("t", "'t"),
        ]

    def test_trailing_apostrophe_is_formatting(self):
        assert self.summary("nothin',\n") == [("nothin", "nothin"), "',\n"]

    def test_several_pieces(self):
        assert self.summary("rock'n'roll") == [
            ("rock", "rock"),
            "'",
            ("n", "'n"),
            "'",
            ("roll", "'roll"),
        ]

    def test_indices_stay_sequential(self):
        tokens = Tokeniser.tokenise_lyrics("I can't, won't")

        assert [t.token_index for t in tokens] == list(range(len(tokens)))


class TestTokeniseAccents:
    def test_accented_word_stays_whole(self):
        tokens = Tokeniser.tokenise_lyrics("Rosé, café")

        words = [t for t in tokens if isinstance(t, WordToken)]
        assert [(t.content, t.normalised) for t in words] == [
            ("Rosé", "rose"),
            ("café", "cafe"),
        ]
        assert words[1].to_layout_dict()["length"] == 4

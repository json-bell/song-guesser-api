import pytest

from app.language.words import clean_text, normalise, is_word, split_text, split_word


class TestCleanText:
    @pytest.mark.parametrize(
        "text,expected",
        [
            (
                "This Is Why We Can\\'t Have Nice Things",
                "This Is Why We Can't Have Nice Things",
            ),
            ("Red (Taylor’s version)", "Red (Taylor's version)"),
            ("Would\\'ve, Could\\'ve", "Would've, Could've"),
            ("can't", "can't"),
            ("no apostrophes", "no apostrophes"),
        ],
    )
    def test_apostrophes_become_plain(self, text, expected):
        assert clean_text(text) == expected

    def test_cleaned_contraction_is_one_word(self):
        assert split_text(clean_text("We Can\\'t Stop")) == ["We", "Can't", "Stop"]


class TestNormalise:
    @pytest.mark.parametrize(
        "text,expected",
        [
            ("Hello", "hello"),
            ("HELLO", "hello"),
            ("Hello!", "hello"),
            ("can't", "can't"),
            ("123ABC", "123abc"),
            ("hello-world", "helloworld"),
            ("", ""),
            # A leading apostrophe stays; trailing ones go (fastText never trained them)
            ("'t", "'t"),
            ("'Cause", "'cause"),
            ("nothin'", "nothin"),
            ("'em''", "'em"),
        ],
    )
    def test_normalise(self, text, expected):
        assert normalise(text) == expected


class TestIsWord:
    @pytest.mark.parametrize(
        "text",
        [
            "hello",
            "HELLO",
            "123",
            "abc123",
            "can't",
            "rock'n'roll",
        ],
    )
    def test_valid_words(self, text):
        assert is_word(text)

    @pytest.mark.parametrize(
        "text",
        [
            "hello world",
            # An apostrophe is only part of a word between two word characters
            "'quoted'",
            "'cause",
            "nothin'",
            "can''t",
            "hello!",
            "hello,",
            "-",
            ".",
            "\n",
            " ",
            "",
        ],
    )
    def test_invalid_words(self, text):
        assert not is_word(text)


class TestSplitText:
    def test_single_word(self):
        assert split_text("hello") == ["hello"]

    def test_only_formatting(self):
        assert split_text("...") == ["..."]

    def test_words_separated_by_space(self):
        assert split_text("hello world") == [
            "hello",
            "world",
        ]

    def test_excludes_single_spaces(self):
        assert split_text("One two three four five six seven") == [
            "One",
            "two",
            "three",
            "four",
            "five",
            "six",
            "seven",
        ]

    def test_punctuation(self):
        assert split_text("Hello, world!") == [
            "Hello",
            ", ",
            "world",
            "!",
        ]

    def test_newlines(self):
        assert split_text("Hello\nworld") == [
            "Hello",
            "\n",
            "world",
        ]

    def test_multiple_spaces(self):
        assert split_text("Hello   world") == [
            "Hello",
            "   ",
            "world",
        ]

    def test_complex_example(self):
        assert split_text("Hello, world! How are you?") == [
            "Hello",
            ", ",
            "world",
            "! ",
            "How",
            "are",
            "you",
            "?",
        ]

    def test_empty_string(self):
        assert split_text("") == []

    def test_leading_formatting(self):
        assert split_text("...Hello") == [
            "...",
            "Hello",
        ]

    def test_trailing_formatting(self):
        assert split_text("Hello...") == [
            "Hello",
            "...",
        ]

    def test_only_whitespace(self):
        assert split_text("   \n\t") == [
            "   \n\t",
        ]


class TestSplitWord:
    @pytest.mark.parametrize(
        "word,expected",
        [
            ("hello", ["hello"]),
            ("Can't", ["Can", "'t"]),
            ("Taylor's", ["Taylor", "'s"]),
            ("90's", ["90", "'s"]),
            ("d'Or", ["d", "'Or"]),
            ("rock'n'roll", ["rock", "'n", "'roll"]),
        ],
    )
    def test_later_pieces_keep_their_apostrophe(self, word, expected):
        assert split_word(word) == expected


class TestSplitTextApostrophes:
    @pytest.mark.parametrize(
        "text,expected",
        [
            ("I can't", ["I", "can't"]),
            # Edge apostrophes join the neighbouring formatting run, keeping its space
            ("it 'cause", ["it", " '", "cause"]),
            ("nothin' else", ["nothin", "' ", "else"]),
            ("nothin',\n", ["nothin", "',\n"]),
            ("sidewalk\n'Cause", ["sidewalk", "\n'", "Cause"]),
            ("'75", ["'", "75"]),
            ("rock 'n' roll", ["rock", " '", "n", "' ", "roll"]),
        ],
    )
    def test_edge_apostrophes_are_formatting(self, text, expected):
        assert split_text(text) == expected

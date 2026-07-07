import pytest

from app.services.words import WordMapper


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
        ],
    )
    def test_normalise(self, text, expected):
        assert WordMapper.normalise(text) == expected


class TestIsWord:
    @pytest.mark.parametrize(
        "text",
        [
            "hello",
            "HELLO",
            "123",
            "abc123",
            "can't",
            "'quoted'",
        ],
    )
    def test_valid_words(self, text):
        assert WordMapper.isWord(text)

    @pytest.mark.parametrize(
        "text",
        [
            "hello world",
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
        assert not WordMapper.isWord(text)


class TestSplitText:
    def test_single_word(self):
        assert WordMapper.split_text("hello") == ["hello"]

    def test_only_formatting(self):
        assert WordMapper.split_text("...") == ["..."]

    def test_words_separated_by_space(self):
        assert WordMapper.split_text("hello world") == [
            "hello",
            "world",
        ]

    def test_excludes_single_spaces(self):
        assert WordMapper.split_text("One two three four five six seven") == [
            "One",
            "two",
            "three",
            "four",
            "five",
            "six",
            "seven",
        ]

    def test_punctuation(self):
        assert WordMapper.split_text("Hello, world!") == [
            "Hello",
            ", ",
            "world",
            "!",
        ]

    def test_newlines(self):
        assert WordMapper.split_text("Hello\nworld") == [
            "Hello",
            "\n",
            "world",
        ]

    def test_multiple_spaces(self):
        assert WordMapper.split_text("Hello   world") == [
            "Hello",
            "   ",
            "world",
        ]

    def test_complex_example(self):
        assert WordMapper.split_text("Hello, world! How are you?") == [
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
        assert WordMapper.split_text("") == []

    def test_leading_formatting(self):
        assert WordMapper.split_text("...Hello") == [
            "...",
            "Hello",
        ]

    def test_trailing_formatting(self):
        assert WordMapper.split_text("Hello...") == [
            "Hello",
            "...",
        ]

    def test_only_whitespace(self):
        assert WordMapper.split_text("   \n\t") == [
            "   \n\t",
        ]

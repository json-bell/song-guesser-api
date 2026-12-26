import pytest

from app.language.tokens import Tokeniser
from app.language.vocabulary import (
    choose_embedded_forms,
    common_keys,
    is_usable_key,
    keys_for_tokens,
    word_key,
)


class TestWordKey:
    @pytest.mark.parametrize(
        ("word", "key"),
        [("The", "the"), ("café", "cafe"), ("’t", "'t"), ("nothin'", "nothin")],
    )
    def test_keys_words_like_lyrics(self, word, key):
        assert word_key(word) == key


class TestIsUsableKey:
    @pytest.mark.parametrize("key", ["love", "22", "'t", "'em"])
    def test_guessable_keys_are_usable(self, key):
        assert is_usable_key(key)

    @pytest.mark.parametrize(
        "key", ["can't", "well-known", ",", "u.s.", "", "www.youtube.com", "μm"]
    )
    def test_unreachable_keys_are_not(self, key):
        assert not is_usable_key(key)


class TestCommonKeys:
    def test_takes_distinct_usable_keys_in_order(self):
        words = [",", "the", "The", "I", "well-known", "café", "cafe", "'t", "love"]

        assert common_keys(words, size=4) == ["the", "i", "cafe", "'t"]

    def test_returns_fewer_when_the_list_runs_out(self):
        assert common_keys(["a", "A", "-"], size=5) == ["a"]


class TestKeysForTokens:
    def test_word_keys_and_bare_endings(self):
        tokens = Tokeniser.tokenise_lyrics("Can't stop, rosé 'em")

        assert keys_for_tokens(tokens) == {"can", "'t", "t", "stop", "rose", "em"}


class TestChooseEmbeddedForms:
    def choose(self, words_with_counts, *keys):
        return choose_embedded_forms(words_with_counts, set(keys), ratio=5)

    def test_raw_form_far_more_common_wins(self):
        # `I` is ~16× as frequent as `i`
        assert self.choose([("I", 1600), ("i", 100)], "i") == {"i": "I"}

    def test_key_wins_when_raw_form_is_not_common_enough(self):
        assert self.choose([("Bell", 200), ("bell", 100)], "bell") == {"bell": "bell"}

    def test_key_wins_when_it_is_the_most_common(self):
        words = [("rose", 400), ("Rose", 390), ("rosé", 10)]

        assert self.choose(words, "rose") == {"rose": "rose"}

    def test_accented_raw_form_follows_the_same_rule(self):
        assert self.choose([("café", 100), ("cafe", 90)], "cafe") == {"cafe": "cafe"}

    def test_ratio_is_inclusive(self):
        assert self.choose([("Ace", 500), ("ace", 100)], "ace") == {"ace": "Ace"}

    def test_most_common_form_when_there_is_no_exact_form(self):
        words = [("Athénée", 50), ("ATHENEE", 5)]

        assert self.choose(words, "athenee") == {"athenee": "Athénée"}

    def test_key_not_in_fasttext_embeds_itself(self):
        assert self.choose([("love", 9)], "spiderboy") == {"spiderboy": "spiderboy"}

    def test_only_requested_keys_are_returned(self):
        words = [("the", 9), ("love", 8)]

        assert self.choose(words, "love") == {"love": "love"}

    def test_curly_apostrophe_form_keeps_fasttext_spelling(self):
        assert self.choose([("’t", 50), ("'t", 40)], "'t") == {"'t": "'t"}
        assert self.choose([("’t", 500), ("'t", 40)], "'t") == {"'t": "’t"}

from typing import List

import fasttext  # type: ignore[import-untyped]


type Embedding = List[float]


DEFAULT_MODEL = "cc.en.300.bin"


class FastTextEmbedder:
    """The 7GB fastText model. Only the seeding scripts load it (`seed-words` for its word
    list, `embed-words` for vectors); the API reads stored vectors instead."""

    def __init__(self, model_name: str = DEFAULT_MODEL) -> None:
        # Fasttext returns an 'Any' type object here
        self.model_name = model_name
        model_path = f"models/{model_name}"
        self._model = fasttext.load_model(model_path)

    def embed(self, text: str) -> Embedding:
        # Enforce the return type boundary explicitly
        result: Embedding = self._model.get_word_vector(text).tolist()
        return result

    def words_with_counts(self) -> list[tuple[str, int]]:
        """The model's whole dictionary, most common first, with each word's count."""
        words, counts = self._model.get_words(include_freq=True)
        return list(zip(words, (int(count) for count in counts)))

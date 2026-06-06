import fasttext  # type: ignore[import-untyped]
from typing import List


class FastTextEmbedder:
    def __init__(self, model_path: str) -> None:
        self._model = fasttext.load_model(model_path)

    def embed(self, text: str) -> List[float]:
        return self._model.get_word_vector(text).tolist()

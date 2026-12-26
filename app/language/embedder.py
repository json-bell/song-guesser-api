from typing import Protocol, List
import fasttext  # type: ignore[import-untyped]


type Embedding = List[float]


# Define the boundary interface using a Protocol
class TextEmbedder(Protocol):
    model_name: str

    def embed(self, text: str) -> Embedding: ...


# 2. Implement the concrete class
DEFAULT_MODEL = "cc.en.300.bin"


class FastTextEmbedder:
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


# 3. Your business logic consumes the Protocol
class EmbedService:
    # Accept anything that adheres to the TextEmbedder protocol
    def __init__(self, embedder: TextEmbedder) -> None:
        self._embedder = embedder
        self.model_name = embedder.model_name

    def embed_text(self, text: str) -> Embedding:
        cleaned = text.strip().lower()
        return self._embedder.embed(cleaned)

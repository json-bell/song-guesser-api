from typing import Protocol, List
import fasttext  # type: ignore[import-untyped]


type Embedding = List[float]


# Define the boundary interface using a Protocol
class TextEmbedder(Protocol):
    def embed(self, text: str) -> Embedding: ...


# 2. Implement the concrete class
DEFAULT_MODEL_PATH = "models/cc.en.300.bin"


class FastTextEmbedder:
    def __init__(self, model_path: str = DEFAULT_MODEL_PATH) -> None:
        # Fasttext returns an 'Any' type object here
        self._model = fasttext.load_model(model_path)

    def embed(self, text: str) -> Embedding:
        # Enforce the return type boundary explicitly
        result: Embedding = self._model.get_word_vector(text).tolist()
        return result


# 3. Your business logic consumes the Protocol
class EmbedService:
    # Accept anything that adheres to the TextEmbedder protocol
    def __init__(self, embedder: TextEmbedder) -> None:
        self._embedder = embedder

    def embed_text(self, text: str) -> Embedding:
        cleaned = text.strip().lower()
        return self._embedder.embed(cleaned)

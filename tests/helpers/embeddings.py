import math

DIMENSIONS = 300


def vector_300(index: int) -> list[float]:
    """One-hot vector: cosine similarity 1 with itself, 0 with any other index."""
    vector = [0.0] * DIMENSIONS
    vector[index] = 1.0
    return vector


def similar_vector(index: int, similarity: float) -> list[float]:
    """Unit vector whose cosine similarity with `vector_300(index)` is `similarity`.

    The remainder goes in the last dimension, so keep fixture indices below it.
    """
    vector = [0.0] * DIMENSIONS
    vector[index] = similarity
    vector[DIMENSIONS - 1] = math.sqrt(1 - similarity**2)
    return vector

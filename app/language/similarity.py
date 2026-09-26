from numpy import dot, asarray
from numpy.linalg import norm
from app.language.embedder import Embedding


def cosine_similarity(
    first: Embedding,
    second: Embedding,
) -> float:
    """
    Calculate cosine similarity between two embeddings.
    """

    a = asarray(first)
    b = asarray(second)

    return float(dot(a, b) / (norm(a) * norm(b)))

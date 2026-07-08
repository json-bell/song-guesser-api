from numpy import dot, array
from numpy.linalg import norm
from app.services.embedder import Embedding


def cosine_similarity(
    first: Embedding,
    second: Embedding,
) -> float:
    """
    Calculate cosine similarity between two embeddings.
    """

    a = array(first)
    b = array(second)

    return float(dot(a, b) / (norm(a) * norm(b)))

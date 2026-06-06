from numpy import dot
from numpy.linalg import norm


class SimilarityCalculator:
    @staticmethod
    def cosine_similarity(
        a: list[float],
        b: list[float],
    ) -> float:
        return float(dot(a, b) / (norm(a) * norm(b)))

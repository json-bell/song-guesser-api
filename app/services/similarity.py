from numpy import dot
from numpy.linalg import norm
from dataclasses import dataclass

from typing import List
from app.services.tokens import Token, WordMapper, TokenType
from app.services.embedder import EmbedService


@dataclass
class Similarity:
    token_id: int
    guess: str
    value: float


@dataclass
class CorrectGuess:
    token_id: int
    guess: str
    text: str


@dataclass
class SimilarityResult:
    similarities: List[Similarity]
    correct: List[CorrectGuess]


class SimilarityCalculator:
    def __init__(self, close_threshold: float, embedder: EmbedService) -> None:
        self.close_threshold = close_threshold
        self.embedder = embedder

    @staticmethod
    def cosine_similarity(
        a: list[float],
        b: list[float],
    ) -> float:
        return float(dot(a, b) / (norm(a) * norm(b)))

    def find_similarities(self, tokens: List[Token], guess: str) -> SimilarityResult:
        normalised_guess = WordMapper.normalise(guess)
        guess_embedding = self.embedder.embed_text(normalised_guess)

        similarities: List[Similarity] = []
        correct: List[CorrectGuess] = []

        for t in tokens:
            if t.type != TokenType.WORD:
                continue

            # Check for correct guess
            # TODO - lemma logic / "close enough to reveal"
            if normalised_guess == t.normalised:  # OR normalised_guess = t.lemma
                correct.append(CorrectGuess(t.token_index, guess, t.text))
                continue

            # Check for close guess
            token_embedding = self.embedder.embed_text(normalised_guess)
            cos_sim = self.cosine_similarity(token_embedding, guess_embedding)
            if cos_sim < self.close_threshold:
                continue

            similarities.append(Similarity(t.token_index, guess, cos_sim))

        return SimilarityResult(similarities, correct)

from typing import Literal

from pydantic import BaseModel


TokenType = Literal["word", "formatting"]


class LayoutToken(BaseModel):
    """
    Safe token representation sent to frontend.

    Word tokens:
        - expose length only

    Formatting tokens:
        - expose their content
    """

    token_id: int
    token_type: TokenType

    length: int | None = None
    content: str | None = None


class GameStartResponse(BaseModel):
    song_id: int
    title_tokens: list[LayoutToken]
    tokens: list[LayoutToken]


class GuessRequest(BaseModel):
    song_id: int
    guessed_word: str


class Thresholds(BaseModel):
    """
    Guess thresholds for one section (title or lyrics).

    similarity >= match → hint; similarity >= reveal → reveal.
    An exact normalised match always reveals.
    """

    match: float
    reveal: float


class SimilarityMatch(BaseModel):
    """
    A word position that crossed the similarity threshold.
    """

    token_id: int
    similarity: float


class Reveal(BaseModel):
    """
    A word that has passed the reveal threshold.
    """

    token_id: int
    content: str


class GuessResponse(BaseModel):
    guess: str

    similarities: list[SimilarityMatch]
    reveals: list[Reveal]

from typing import Literal

from pydantic import BaseModel, Field


TokenType = Literal["word", "formatting"]

DEFAULT_MATCH_THRESHOLD = 0.60
DEFAULT_REVEAL_THRESHOLD = 1.0

# The longest song takes about 0.4s for this many.
MAX_GUESSES = 500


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


class GuessesRequest(BaseModel):
    guesses: list[str] = Field(min_length=1, max_length=MAX_GUESSES)

    threshold: float = Field(DEFAULT_MATCH_THRESHOLD, ge=0, le=1)
    reveal_threshold: float = Field(DEFAULT_REVEAL_THRESHOLD, ge=0, le=1)
    title_threshold: float = Field(DEFAULT_MATCH_THRESHOLD, ge=0, le=1)
    title_reveal_threshold: float = Field(DEFAULT_REVEAL_THRESHOLD, ge=0, le=1)


class GuessError(BaseModel):
    detail: str
    code: str


class FailedGuess(BaseModel):
    """
    A guess that couldn't be scored, among others that could.
    """

    guess: str
    error: GuessError


class GuessesResponse(BaseModel):
    """
    One result per guess, in the order sent.
    """

    results: list[GuessResponse | FailedGuess]

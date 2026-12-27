from pydantic import BaseModel


class VocabularyHealthResponse(BaseModel):
    words: int
    embedded: int
    missing: list[str]

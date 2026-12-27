import os
from typing import Annotated

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

ENV = os.getenv("ENV", "dev")


class Settings(BaseSettings):
    database_url: str

    # NoDecode: read as comma-separated text rather than pydantic-settings' default, JSON
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:3000"]

    model_config = SettingsConfigDict(
        env_file=".env.test" if ENV == "test" else ".env",
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_origins(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        # Browsers send origins without a trailing slash, so one here would never match
        origins = [origin.strip().rstrip("/") for origin in value.split(",")]
        return [origin for origin in origins if origin]


settings = Settings()

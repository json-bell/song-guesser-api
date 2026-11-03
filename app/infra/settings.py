import os

from pydantic_settings import BaseSettings, SettingsConfigDict

ENV = os.getenv("ENV", "dev")


class Settings(BaseSettings):
    database_url: str

    model_config = SettingsConfigDict(
        env_file=".env.test" if ENV == "test" else ".env",
    )


settings = Settings()

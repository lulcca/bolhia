from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# The .env lives at the monorepo root, shared with the Nuxt platform.
ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """Environment variables, validated once when the service starts."""

    model_config = SettingsConfigDict(env_file=ROOT_ENV, extra="ignore")

    database_url: str
    openai_api_key: str | None = None

    @field_validator("openai_api_key")
    @classmethod
    def empty_key_is_missing(cls, value: str | None) -> str | None:
        # `OPENAI_API_KEY=` with nothing after it means "not set".
        return value or None


settings = Settings()

from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# The .env lives at the monorepo root, shared with the Nuxt platform.
ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """Environment variables, validated once when the service starts."""

    model_config = SettingsConfigDict(env_file=ROOT_ENV, extra="ignore")

    database_url: str
    # Keeps the visitors' message counters (rate limit). Docker sets it to the `redis` service.
    redis_url: str = "redis://localhost:6379"
    # The Nuxt platform's address: its Playground can always show the chat, whatever the agent's domains.
    platform_url: str = "http://localhost:3000"
    # Behind a proxy (Railway), every request comes from the proxy's address: the visitor's real IP is
    # in a header the proxy sets. Only name a header the proxy overwrites, or visitors could fake
    # their IP and skip the rate limit. Unset (local dev): the connection's own address.
    client_ip_header: str | None = None
    openai_api_key: str | None = None
    # Shared secret for platform -> agent service calls. Nuxt only reads variables
    # prefixed with NUXT_, so both services use that name for the same value.
    internal_api_secret: str | None = Field(default=None, validation_alias="NUXT_INTERNAL_API_SECRET")

    # Langfuse (tracing). Without the two keys, tracing is simply off. The URL depends on the region
    # picked when creating the Langfuse account (EU: cloud.langfuse.com, US: us.cloud.langfuse.com).
    langfuse_public_key: str | None = None
    langfuse_secret_key: str | None = None
    langfuse_base_url: str = "https://cloud.langfuse.com"
    # Tags every trace, so development and production share a Langfuse project but stay apart.
    langfuse_environment: str = "development"

    @field_validator(
        "openai_api_key", "internal_api_secret", "langfuse_public_key", "langfuse_secret_key", "client_ip_header"
    )
    @classmethod
    def empty_is_missing(cls, value: str | None) -> str | None:
        # `OPENAI_API_KEY=` with nothing after it means "not set".
        return value or None


settings = Settings()

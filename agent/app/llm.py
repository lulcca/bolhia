from pydantic_ai.embeddings import Embedder
from pydantic_ai.embeddings.openai import OpenAIEmbeddingModel
from pydantic_ai.models import Model
from pydantic_ai.models.openai import OpenAIResponsesModel
from pydantic_ai.providers.openai import OpenAIProvider

from .agents import AgentConfig
from .config import settings

# Returns 1536 numbers per text: must match the `chunks.embedding` column (platform schema).
# Changing it means re-indexing every agent, since old and new vectors can't be compared.
EMBEDDING_MODEL = "text-embedding-3-small"


class ProviderNotConfiguredError(Exception):
    """The agent's AI provider has no API key (or isn't supported yet)."""


def openai_provider() -> OpenAIProvider:
    if settings.openai_api_key is None:
        raise ProviderNotConfiguredError("OPENAI_API_KEY is not set")
    return OpenAIProvider(api_key=settings.openai_api_key)


def build_chat_model(agent: AgentConfig) -> Model:
    """Turns the provider + model saved on the platform into a Pydantic AI model."""
    if agent.model_provider != "openai":
        raise ProviderNotConfiguredError(f"Provider not supported yet: {agent.model_provider}")
    return OpenAIResponsesModel(agent.model_name, provider=openai_provider())


def build_embedder() -> Embedder:
    """Embeddings always use OpenAI, whatever chat model the agent picked."""
    return Embedder(OpenAIEmbeddingModel(EMBEDDING_MODEL, provider=openai_provider()))

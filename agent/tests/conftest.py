from collections.abc import Iterator, Sequence
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic_ai import models
from pydantic_ai.embeddings import Embedder, TestEmbeddingModel

from app.agents import AgentConfig
from app.chunking import Chunk
from app.config import settings
from app.main import app, get_embedder, get_repository

# Safety net: any test that tries to call a real LLM fails instead of spending tokens.
models.ALLOW_MODEL_REQUESTS = False
# Fake secrets so the code paths that need them can run; nothing here reaches OpenAI.
settings.openai_api_key = "sk-test-not-a-real-key"
settings.internal_api_secret = "test-internal-secret"

BAKERY = AgentConfig(
    id=uuid4(),
    name="Golden Crust Bakery",
    instructions="You are the friendly assistant for Golden Crust Bakery.",
    allowed_domains=["localhost"],
    model_provider="openai",
    model_name="gpt-6-luna",
)
BAKERY_DOCS = "# Location and hours\nMonday to Saturday: 7 am to 7 pm.\n\n# Pastries\nCinnamon rolls at 8 am."


class FakeAgentRepository:
    """Stands in for the database: knows a single agent, `agt_bakery`."""

    def __init__(self) -> None:
        self.saved_chunks: list[Chunk] = []
        self.saved_embeddings: list[Sequence[float]] = []

    async def get_active_by_public_id(self, public_id: str) -> AgentConfig | None:
        return BAKERY if public_id == "agt_bakery" else None

    async def get_documentation(self, agent_id: UUID) -> str | None:
        return BAKERY_DOCS if agent_id == BAKERY.id else None

    async def replace_chunks(self, agent_id: UUID, chunks, embeddings) -> None:
        self.saved_chunks, self.saved_embeddings = list(chunks), list(embeddings)

    async def search_chunks(self, agent_id: UUID, question: str, embedding, limit: int = 5) -> list[Chunk]:
        return [Chunk("Location and hours", "Monday to Saturday: 7 am to 7 pm.")]


@pytest.fixture
def repository() -> FakeAgentRepository:
    return FakeAgentRepository()


@pytest.fixture
def client(repository: FakeAgentRepository) -> Iterator[TestClient]:
    """HTTP client that calls the API in memory, with fakes instead of Postgres and OpenAI."""
    app.dependency_overrides[get_repository] = lambda: repository
    app.dependency_overrides[get_embedder] = lambda: Embedder(TestEmbeddingModel(dimensions=1536))
    yield TestClient(app)
    app.dependency_overrides.clear()

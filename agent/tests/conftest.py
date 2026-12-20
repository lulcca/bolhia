from collections.abc import Iterator, Sequence
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic_ai import models
from pydantic_ai.embeddings import Embedder, TestEmbeddingModel
from pydantic_ai.models.test import TestModel

from app.agents import AgentConfig
from app.chat import rewrite_agent
from app.chunking import Chunk
from app.config import settings
from app.main import app, get_embedder, get_rate_limiter, get_repository

# Safety net: any test that tries to call a real LLM fails instead of spending tokens.
models.ALLOW_MODEL_REQUESTS = False
# Fake secrets so the code paths that need them can run; nothing here reaches OpenAI.
settings.openai_api_key = "sk-test-not-a-real-key"
settings.internal_api_secret = "test-internal-secret"
# Tracing stays off in tests, even if your .env has Langfuse keys: nothing is sent to Langfuse.
settings.langfuse_public_key = settings.langfuse_secret_key = None

BAKERY = AgentConfig(
    id=uuid4(),
    name="Golden Crust Bakery",
    instructions="You are the friendly assistant for Golden Crust Bakery.",
    allowed_domains=["localhost"],
    model_provider="openai",
    model_name="gpt-6-luna",
    monthly_token_limit=1_000_000,
    visitor_messages_per_minute=10,
)
BAKERY_DOCS = "# Location and hours\nMonday to Saturday: 7 am to 7 pm.\n\n# Pastries\nCinnamon rolls at 8 am."


class FakeAgentRepository:
    """Stands in for the database: knows a single agent, `agt_bakery`."""

    def __init__(self) -> None:
        self.saved_chunks: list[Chunk] = []
        self.saved_embeddings: list[Sequence[float]] = []
        self.saved_leads: list[dict] = []
        self.searched_queries: list[str] = []
        self.recorded_usage: list[dict] = []
        self.monthly_tokens = 0  # tests set it to simulate an agent that used its tokens
        self.agent = BAKERY  # tests swap it for a copy with other limits

    async def get_active_by_public_id(self, public_id: str) -> AgentConfig | None:
        return self.agent if public_id == "agt_bakery" else None

    async def get_documentation(self, agent_id: UUID) -> str | None:
        return BAKERY_DOCS if agent_id == BAKERY.id else None

    async def replace_chunks(self, agent_id: UUID, chunks, embeddings) -> None:
        self.saved_chunks, self.saved_embeddings = list(chunks), list(embeddings)

    async def save_lead(self, agent_id: UUID, contact: str, question: str, name: str | None) -> None:
        self.saved_leads.append({"contact": contact, "question": question, "name": name})

    async def search_chunks(self, agent_id: UUID, question: str, embedding, limit: int = 5) -> list[Chunk]:
        self.searched_queries.append(question)
        return [Chunk("Location and hours", "Monday to Saturday: 7 am to 7 pm.")]


    async def get_monthly_tokens(self, agent_id: UUID) -> int:
        return self.monthly_tokens

    async def record_usage(self, agent_id: UUID, model_name: str, input_tokens: int, output_tokens: int) -> None:
        self.recorded_usage.append({"model_name": model_name, "input": input_tokens, "output": output_tokens})


class FakeRateLimiter:
    """Stands in for RateLimiter: counts messages per key, with no minutes, so a test never
    crosses into the next minute and sees its counts reset."""

    def __init__(self) -> None:
        self.counts: dict[str, int] = {}

    def allow(self, key: str, limit: int) -> bool:
        self.counts[key] = self.counts.get(key, 0) + 1
        return self.counts[key] <= limit


@pytest.fixture
def repository() -> FakeAgentRepository:
    return FakeAgentRepository()


@pytest.fixture
def client(repository: FakeAgentRepository) -> Iterator[TestClient]:
    """HTTP client that calls the API in memory, with fakes instead of Postgres and OpenAI."""
    app.dependency_overrides[get_repository] = lambda: repository
    app.dependency_overrides[get_embedder] = lambda: Embedder(TestEmbeddingModel(dimensions=1536))
    rate_limiter = FakeRateLimiter()  # one per test, so counts don't leak between tests
    app.dependency_overrides[get_rate_limiter] = lambda: rate_limiter
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def fake_rewrite():
    """Every test gets a fake question rewriter; tests about rewriting override it again."""
    with rewrite_agent.override(model=TestModel(custom_output_text="Standalone question?")):
        yield

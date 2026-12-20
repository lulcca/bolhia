from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic_ai import models

from app.agents import AgentConfig
from app.config import settings
from app.main import app, get_repository

# Safety net: any test that tries to call a real LLM fails instead of spending tokens.
models.ALLOW_MODEL_REQUESTS = False
# A fake key so the OpenAI model can be built; the line above guarantees it's never used.
settings.openai_api_key = "sk-test-not-a-real-key"

BAKERY = AgentConfig(
    id=uuid4(),
    name="Golden Crust Bakery",
    instructions="You are the friendly assistant for Golden Crust Bakery.",
    documentation="# Location and hours\nMonday to Saturday: 7 am to 7 pm.",
    allowed_domains=["localhost"],
    model_provider="openai",
    model_name="gpt-6-luna",
)


class FakeAgentRepository:
    """Stands in for the database: knows a single agent, `agt_bakery`."""

    async def get_active_by_public_id(self, public_id: str) -> AgentConfig | None:
        return BAKERY if public_id == "agt_bakery" else None


@pytest.fixture
def client() -> Iterator[TestClient]:
    """HTTP client that calls the API in memory, with the fake repository instead of Postgres."""
    app.dependency_overrides[get_repository] = FakeAgentRepository
    yield TestClient(app)
    app.dependency_overrides.clear()

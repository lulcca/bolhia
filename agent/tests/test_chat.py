import pytest
from fastapi.testclient import TestClient
from pydantic_ai.messages import ModelMessage, ModelResponse, TextPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.models.test import TestModel

from app.chat import chat_agent
from app.config import settings


def ask(client: TestClient, message: str = "When do you open?", agent_id: str = "agt_bakery"):
    return client.post("/chat", json={"agent_id": agent_id, "message": message})


def test_chat_returns_the_agent_reply(client: TestClient) -> None:
    with chat_agent.override(model=TestModel(custom_output_text="We open at 7 am.", call_tools=[])):
        response = ask(client)

    assert response.status_code == 200
    assert response.json() == {"reply": "We open at 7 am."}


def test_chat_sends_instructions_and_retrieved_excerpts_to_the_model(client: TestClient) -> None:
    seen: dict[str, str] = {}

    def fake_llm(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        # FunctionModel lets us look at exactly what the LLM would receive.
        seen["instructions"] = info.instructions or ""
        return ModelResponse(parts=[TextPart("ok")])

    with chat_agent.override(model=FunctionModel(fake_llm)):
        ask(client)

    assert "friendly assistant for Golden Crust Bakery" in seen["instructions"]
    # The retrieved chunk, with its heading path...
    assert "Location and hours\n\nMonday to Saturday: 7 am to 7 pm." in seen["instructions"]
    # ...and nothing that retrieval didn't return.
    assert "Cinnamon rolls" not in seen["instructions"]
    assert "say you don't know" in seen["instructions"]


def test_chat_tells_the_model_when_nothing_was_found(client: TestClient, repository, monkeypatch) -> None:
    seen: dict[str, str] = {}

    async def no_results(*args, **kwargs):
        return []

    def fake_llm(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        seen["instructions"] = info.instructions or ""
        return ModelResponse(parts=[TextPart("I don't know.")])

    monkeypatch.setattr(repository, "search_chunks", no_results)
    with chat_agent.override(model=FunctionModel(fake_llm)):
        ask(client, "Do you sell bikes?")

    assert "No relevant documentation was found" in seen["instructions"]


def test_chat_returns_404_for_unknown_agent(client: TestClient) -> None:
    assert ask(client, agent_id="agt_missing").status_code == 404


@pytest.mark.parametrize("message", ["", "x" * 2_001])
def test_chat_rejects_empty_or_huge_messages(client: TestClient, message: str) -> None:
    assert ask(client, message).status_code == 422


def test_chat_returns_503_when_the_provider_has_no_key(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(settings, "openai_api_key", None)

    response = ask(client)

    assert response.status_code == 503
    assert response.json() == {"detail": "OPENAI_API_KEY is not set"}

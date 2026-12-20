from fastapi.testclient import TestClient
from pydantic_ai.messages import ModelMessage, ModelResponse, TextPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.models.test import TestModel

from app.chat import chat_agent
from app.config import settings


def test_chat_returns_the_agent_reply(client: TestClient) -> None:
    with chat_agent.override(model=TestModel(custom_output_text="We open at 7 am.")):
        response = client.post("/chat", json={"agent_id": "agt_bakery", "message": "When do you open?"})

    assert response.status_code == 200
    assert response.json() == {"reply": "We open at 7 am."}


def test_chat_sends_instructions_and_documentation_to_the_model(client: TestClient) -> None:
    seen: dict[str, str] = {}

    def fake_llm(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        # FunctionModel lets us look at exactly what the LLM would receive.
        seen["instructions"] = info.instructions or ""
        return ModelResponse(parts=[TextPart("ok")])

    with chat_agent.override(model=FunctionModel(fake_llm)):
        client.post("/chat", json={"agent_id": "agt_bakery", "message": "When do you open?"})

    assert "friendly assistant for Golden Crust Bakery" in seen["instructions"]
    assert "Monday to Saturday: 7 am to 7 pm." in seen["instructions"]
    assert "say you don't know" in seen["instructions"]


def test_chat_returns_404_for_unknown_agent(client: TestClient) -> None:
    response = client.post("/chat", json={"agent_id": "agt_missing", "message": "Hi"})

    assert response.status_code == 404


def test_chat_rejects_empty_message(client: TestClient) -> None:
    response = client.post("/chat", json={"agent_id": "agt_bakery", "message": ""})

    assert response.status_code == 422


def test_chat_returns_503_when_the_provider_has_no_key(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(settings, "openai_api_key", None)

    response = client.post("/chat", json={"agent_id": "agt_bakery", "message": "Hi"})

    assert response.status_code == 503

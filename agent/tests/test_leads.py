import pytest
from fastapi.testclient import TestClient
from pydantic_ai.messages import (
    ModelMessage,
    ModelRequest,
    ModelResponse,
    TextPart,
    ToolCallPart,
    ToolReturnPart,
    UserPromptPart,
)
from pydantic_ai.models.function import AgentInfo, FunctionModel

from app.chat import chat_agent, is_valid_contact

HISTORY = [
    {"role": "user", "content": "Do you have gluten-free bread?"},
    {"role": "assistant", "content": "I'm not sure. Can I get your email so our team can follow up?"},
]


def ask(client: TestClient, message: str, history=HISTORY):
    return client.post("/chat", json={"agent_id": "agt_bakery", "message": message, "history": history})


def last_part(messages: list[ModelMessage]):
    return messages[-1].parts[-1]


def test_history_is_sent_to_the_model(client: TestClient) -> None:
    seen: list[ModelMessage] = []

    def fake_llm(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        seen.extend(messages)
        return ModelResponse(parts=[TextPart("ok")])

    with chat_agent.override(model=FunctionModel(fake_llm)):
        ask(client, "joe@example.com")

    texts = [part.content for message in seen for part in message.parts if hasattr(part, "content")]
    assert texts == [
        "Do you have gluten-free bread?",
        "I'm not sure. Can I get your email so our team can follow up?",
        "joe@example.com",
    ]


def test_agent_saves_the_lead_with_the_earlier_question(client: TestClient, repository) -> None:
    def fake_llm(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        # 1st call: the model asks to run the tool. 2nd call: it sees the tool's result and replies.
        part = last_part(messages)
        if isinstance(part, ToolReturnPart) and part.outcome == "success":
            return ModelResponse(parts=[TextPart("Thanks Joe, our team will get in touch!")])
        return ModelResponse(
            parts=[
                ToolCallPart(
                    "save_lead",
                    {"contact": "joe@example.com", "question": "Do you have gluten-free bread?", "name": "Joe"},
                )
            ]
        )

    with chat_agent.override(model=FunctionModel(fake_llm)):
        response = ask(client, "Sure, I'm Joe: joe@example.com")

    assert response.json() == {"reply": "Thanks Joe, our team will get in touch!"}
    assert repository.saved_leads == [
        {"contact": "joe@example.com", "question": "Do you have gluten-free bread?", "name": "Joe"}
    ]


def test_invalid_contact_is_sent_back_to_the_model_and_not_saved(client: TestClient, repository) -> None:
    def fake_llm(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        # A ModelRetry comes back to the model as the tool's result, marked as "retried".
        if getattr(last_part(messages), "outcome", None) == "retried":
            return ModelResponse(parts=[TextPart("Could you share a valid email or phone number?")])
        return ModelResponse(parts=[ToolCallPart("save_lead", {"contact": "joe", "question": "Gluten-free?"})])

    with chat_agent.override(model=FunctionModel(fake_llm)):
        response = ask(client, "my email is joe")

    assert response.json() == {"reply": "Could you share a valid email or phone number?"}
    assert repository.saved_leads == []


def test_history_longer_than_20_messages_is_rejected(client: TestClient) -> None:
    history = [{"role": "user", "content": "hi"}] * 21

    assert ask(client, "hello", history).status_code == 422


@pytest.mark.parametrize(
    ("contact", "valid"),
    [
        ("joe@example.com", True),
        ("+1 (555) 123-4567", True),
        ("555.123.4567", True),
        ("joe", False),
        ("joe@example", False),
        ("123", False),
        ("call me maybe", False),
    ],
)
def test_contact_validation(contact: str, valid: bool) -> None:
    assert is_valid_contact(contact) is valid

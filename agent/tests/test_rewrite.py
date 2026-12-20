from fastapi.testclient import TestClient
from pydantic_ai.messages import ModelMessage, ModelResponse, TextPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.models.test import TestModel

from app.chat import chat_agent, rewrite_agent

HISTORY = [
    {"role": "user", "content": "Do you have gluten-free bread?"},
    {"role": "assistant", "content": "Yes, on Tuesdays and Fridays."},
]


def ask(client: TestClient, message: str, history=()):
    with chat_agent.override(model=TestModel(custom_output_text="ok", call_tools=[])):
        return client.post("/chat", json={"agent_id": "agt_bakery", "message": message, "history": list(history)})


def test_first_message_is_searched_as_is_without_rewriting(client: TestClient, repository) -> None:
    calls: list[str] = []

    def rewriter(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        calls.append("called")
        return ModelResponse(parts=[TextPart("should not be used")])

    with rewrite_agent.override(model=FunctionModel(rewriter)):
        ask(client, "Do you have gluten-free bread?")

    assert calls == []  # no extra model call for a first message
    assert repository.searched_queries == ["Do you have gluten-free bread?"]


def test_follow_up_is_rewritten_with_the_conversation_before_searching(client: TestClient, repository) -> None:
    seen: list[str] = []

    def rewriter(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        seen.append(messages[-1].parts[-1].content)
        return ModelResponse(parts=[TextPart("Do you have gluten-free bread on Sundays?")])

    with rewrite_agent.override(model=FunctionModel(rewriter)):
        ask(client, "and on Sundays?", HISTORY)

    # The rewriter sees the conversation and the new message...
    assert seen == [
        "user: Do you have gluten-free bread?\nassistant: Yes, on Tuesdays and Fridays.\nuser: and on Sundays?"
    ]
    # ...and the search uses its standalone question.
    assert repository.searched_queries == ["Do you have gluten-free bread on Sundays?"]

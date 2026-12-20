import pytest
from fastapi.testclient import TestClient
from pydantic_ai.messages import ModelMessage
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.models.test import TestModel

from app.chat import chat_agent
from app.main import LIMIT_REACHED_REPLY

from .conftest import BAKERY

QUIET_MODEL = TestModel(custom_output_text="We open at 7 am.", call_tools=[])


def ask(client: TestClient, **extra):
    return client.post("/chat", json={"agent_id": "agt_bakery", "message": "When do you open?", **extra})


def test_a_visitor_over_the_per_minute_limit_gets_429(client: TestClient, repository) -> None:
    repository.agent = BAKERY.model_copy(update={"visitor_messages_per_minute": 2})
    with chat_agent.override(model=QUIET_MODEL):
        statuses = [ask(client).status_code for _ in range(3)]
    assert statuses == [200, 200, 429]


def test_an_agent_over_its_monthly_tokens_answers_without_calling_the_llm(client: TestClient, repository) -> None:
    repository.monthly_tokens = BAKERY.monthly_token_limit

    response = ask(client)  # no model override: calling the LLM would fail the test

    assert response.json() == {"reply": LIMIT_REACHED_REPLY}
    assert repository.searched_queries == []
    assert repository.recorded_usage == []


def test_each_reply_records_its_tokens(client: TestClient, repository) -> None:
    with chat_agent.override(model=QUIET_MODEL):
        ask(client)

    [usage] = repository.recorded_usage
    assert usage["model_name"] == BAKERY.model_name
    assert usage["input"] > 0 and usage["output"] > 0


def test_tokens_are_recorded_even_when_the_answer_fails(client: TestClient, repository) -> None:
    def broken_model(messages: list[ModelMessage], info: AgentInfo):
        raise RuntimeError("The provider is down")

    # With history, the question rewrite (fake, but with token counts) runs before the failing call.
    history = [{"role": "user", "content": "Hi"}, {"role": "assistant", "content": "Hello!"}]
    with chat_agent.override(model=FunctionModel(broken_model)), pytest.raises(RuntimeError):
        ask(client, history=history)

    [usage] = repository.recorded_usage
    assert usage["input"] > 0

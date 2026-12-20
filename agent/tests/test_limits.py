import pytest
from fastapi.testclient import TestClient
from pydantic_ai.messages import ModelMessage
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.models.test import TestModel

from app.chat import chat_agent
from app.config import settings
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


def test_behind_a_proxy_each_visitor_is_counted_by_the_proxy_header(
    client: TestClient, repository, monkeypatch: pytest.MonkeyPatch
) -> None:
    # In production every request comes from the proxy: the header tells visitors apart.
    monkeypatch.setattr(settings, "client_ip_header", "X-Real-IP")
    repository.agent = BAKERY.model_copy(update={"visitor_messages_per_minute": 1})
    with chat_agent.override(model=QUIET_MODEL):
        first = ask_from(client, "203.0.113.1")
        same_visitor_again = ask_from(client, "203.0.113.1")
        another_visitor = ask_from(client, "203.0.113.2")
    assert (first, same_visitor_again, another_visitor) == (200, 429, 200)


def ask_from(client: TestClient, ip: str) -> int:
    return client.post(
        "/chat", json={"agent_id": "agt_bakery", "message": "When do you open?"}, headers={"X-Real-IP": ip}
    ).status_code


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

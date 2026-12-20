import pytest
from fastapi.testclient import TestClient
from pydantic_ai.models.test import TestModel

from app.chat import chat_agent
from app.agents import AgentConfig
from app.main import frame_ancestors, text_color_on

from .conftest import BAKERY


def test_widget_script_is_served_as_javascript(client: TestClient) -> None:
    response = client.get("/widget.js")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/javascript")
    assert "data-agent-id" in response.text


def test_chat_frame_shows_the_agent_only_on_its_allowed_domains(client: TestClient) -> None:
    response = client.get("/frame/agt_bakery")
    assert response.status_code == 200
    assert "Golden Crust Bakery" in response.text
    assert 'data-agent-id="agt_bakery"' in response.text
    assert response.headers["content-security-policy"] == "frame-ancestors http://localhost:3000 localhost:*"


def test_chat_frame_escapes_the_agent_name(client: TestClient, repository) -> None:
    repository.agent = BAKERY.model_copy(update={"name": "<script>alert(1)</script>"})
    response = client.get("/frame/agt_bakery")
    assert "<script>alert(1)</script>" not in response.text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in response.text


def test_chat_frame_returns_404_for_unknown_agent(client: TestClient) -> None:
    assert client.get("/frame/agt_nobody").status_code == 404


def test_widget_config_gives_an_active_agent_its_colors(client: TestClient) -> None:
    response = client.get("/widget/agt_bakery/config")
    assert response.json() == {"active": True, "color": "#ec4899", "text_color": "#ffffff"}
    # Readable by widget.js on any site
    assert response.headers["access-control-allow-origin"] == "*"


def test_widget_config_hides_paused_and_unknown_agents(client: TestClient) -> None:
    # The repository only finds active agents, so a paused one looks like an unknown one.
    assert client.get("/widget/agt_nobody/config").json() == {"active": False, "color": None, "text_color": None}


def test_chat_frame_uses_the_agent_color(client: TestClient, repository) -> None:
    repository.agent = BAKERY.model_copy(update={"color": "#fde047"})
    response = client.get("/frame/agt_bakery")
    assert "--brand: #fde047; --on-brand: #18181b;" in response.text


@pytest.mark.parametrize(
    ("background", "text"),
    [
        ("#ec4899", "#ffffff"),  # BolhIA pink
        ("#b45309", "#ffffff"),  # dark amber
        ("#fde047", "#18181b"),  # light yellow: white would be unreadable
        ("#ffffff", "#18181b"),
        ("#000000", "#ffffff"),
    ],
)
def test_text_color_reads_on_the_agent_color(background: str, text: str) -> None:
    assert text_color_on(background) == text


def test_agent_color_falls_back_to_the_default_when_it_is_not_hex() -> None:
    # It goes into CSS: anything that could break out of the value is replaced.
    agent = AgentConfig.model_validate({**BAKERY.model_dump(), "color": "red; } body { display: none"})
    assert agent.color == "#ec4899"


@pytest.mark.parametrize(
    ("domains", "header"),
    [
        ([], "http://localhost:3000"),  # no domains: only the platform's Playground
        (["localhost"], "http://localhost:3000 localhost:*"),  # no port: any port
        (["localhost:5500", "store.com"], "http://localhost:3000 localhost:5500 store.com:*"),
    ],
)
def test_frame_ancestors(domains: list[str], header: str) -> None:
    assert frame_ancestors(domains) == header


def test_chat_accepts_a_conversation_id(client: TestClient) -> None:
    with chat_agent.override(model=TestModel(custom_output_text="Hi!", call_tools=[])):
        response = client.post(
            "/chat", json={"agent_id": "agt_bakery", "message": "Hello", "conversation_id": "c0ffee-1234"}
        )
    assert response.json() == {"reply": "Hi!"}

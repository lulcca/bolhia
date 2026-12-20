from uuid import uuid4

from fastapi.testclient import TestClient

from app.chunking import Chunk
from tests.conftest import BAKERY

SECRET = {"X-Internal-Secret": "test-internal-secret"}


def replace_chunks(client: TestClient, agent_id=BAKERY.id, headers=SECRET):
    return client.put(f"/agents/{agent_id}/chunks", headers=headers)


def test_replace_chunks_splits_and_embeds_the_documentation(client: TestClient, repository) -> None:
    response = replace_chunks(client)

    assert response.status_code == 200
    assert response.json() == {"chunks": 2}
    assert repository.saved_chunks == [
        Chunk("Location and hours", "Monday to Saturday: 7 am to 7 pm."),
        Chunk("Pastries", "Cinnamon rolls at 8 am."),
    ]
    # One vector per chunk, with the size the database column expects.
    assert [len(vector) for vector in repository.saved_embeddings] == [1536, 1536]


def test_replace_chunks_rejects_a_missing_or_wrong_secret(client: TestClient, repository) -> None:
    assert replace_chunks(client, headers={}).status_code == 401
    assert replace_chunks(client, headers={"X-Internal-Secret": "guess"}).status_code == 401
    assert repository.saved_chunks == []


def test_replace_chunks_returns_404_for_unknown_agent(client: TestClient) -> None:
    assert replace_chunks(client, agent_id=uuid4()).status_code == 404

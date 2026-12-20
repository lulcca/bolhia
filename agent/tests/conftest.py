import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client() -> TestClient:
    """HTTP client that calls the API in memory, without starting a server."""
    return TestClient(app)

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from funk.app import create_app
from funk.config import Settings


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    data = tmp_path / "data"
    data.mkdir()
    return Settings(data=data, admin_user="greta", admin_password="geheim123", api_token="tok", secret="s" * 32)


@pytest.fixture
def app(settings: Settings):
    return create_app(settings, background=False)


@pytest.fixture
def client(app) -> TestClient:
    return TestClient(app)


@pytest.fixture
def api(client: TestClient) -> TestClient:
    """A client that sends the API key."""
    client.headers["Authorization"] = "Bearer tok"
    return client


def login(client: TestClient, name: str = "greta", password: str = "geheim123") -> None:
    res = client.post("/api/login", json={"username": name, "password": password})
    assert res.status_code == 200, res.text

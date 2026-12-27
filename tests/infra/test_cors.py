import pytest
from fastapi.testclient import TestClient

from app.infra.settings import settings
from app.main import create_application


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setattr(settings, "cors_origins", ["https://swiftle.example"])
    return TestClient(create_application())


def test_configured_origin_is_allowed(client: TestClient) -> None:
    response = client.get("/health/", headers={"Origin": "https://swiftle.example"})

    assert response.headers["access-control-allow-origin"] == "https://swiftle.example"
    assert "access-control-allow-credentials" not in response.headers


def test_other_origins_are_refused(client: TestClient) -> None:
    response = client.get("/health/", headers={"Origin": "http://localhost:3000"})

    assert "access-control-allow-origin" not in response.headers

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


def test_browsers_can_read_unexpected_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "cors_origins", ["https://swiftle.example"])
    app = create_application()

    @app.get("/crash")
    def crash() -> None:
        raise RuntimeError("database exploded")

    response = TestClient(app).get(
        "/crash", headers={"Origin": "https://swiftle.example"}
    )

    assert response.status_code == 500
    assert response.json() == {
        "detail": "Something went wrong.",
        "code": "internal_error",
    }
    assert response.headers["access-control-allow-origin"] == "https://swiftle.example"

import pytest

from app.infra.settings import Settings


def load_settings() -> Settings:
    return Settings(_env_file=None)


@pytest.fixture(autouse=True)
def database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://localhost/unused_test")


def test_cors_origins_default_to_the_local_app(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CORS_ORIGINS", raising=False)

    assert load_settings().cors_origins == ["http://localhost:3000"]


def test_cors_origins_are_comma_separated(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "https://a.example, https://b.example/,")

    assert load_settings().cors_origins == ["https://a.example", "https://b.example"]

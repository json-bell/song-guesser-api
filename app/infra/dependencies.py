from collections.abc import Generator
from datetime import UTC, datetime

from app.infra.db import SessionLocal


def get_db() -> Generator:

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


def current_time() -> datetime:
    """The time in UTC. A dependency so tests can set it."""
    return datetime.now(UTC)

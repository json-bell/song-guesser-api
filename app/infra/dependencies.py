import asyncio
from collections.abc import AsyncGenerator, Generator
from datetime import UTC, datetime

from fastapi import Depends

from app.infra.db import SessionLocal

# Fewer than the connection pool's 15, so a request that has a slot never waits for a connection.
DATABASE_SLOTS = asyncio.Semaphore(10)


async def database_slot() -> AsyncGenerator[None]:
    """Requests queue here, holding nothing. Queueing for a connection instead would hold a
    worker thread, which the requests that have the connections need to finish: with about 55
    at once, everything stopped for 30 seconds and then failed."""
    async with DATABASE_SLOTS:
        yield


# "function" gives the connection and the slot back before the response is sent, so a slow
# phone doesn't hold them.
def get_db(slot: None = Depends(database_slot, scope="function")) -> Generator:

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


def current_time() -> datetime:
    """The time in UTC. A dependency so tests can set it."""
    return datetime.now(UTC)

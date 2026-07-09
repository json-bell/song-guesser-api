from pgvector.psycopg2 import register_vector  # type: ignore[import-untyped]
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.infra.settings import settings

engine = create_engine(
    settings.database_url,
)


@event.listens_for(engine, "connect")
def receive_connect(dbapi_connection, connection_record) -> None:
    """Triggered every time a raw database connection is opened."""
    register_vector(dbapi_connection)


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)

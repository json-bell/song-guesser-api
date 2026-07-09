from pathlib import Path

from sqlalchemy import text

from app.infra.db import engine


def main() -> None:
    schema_file = Path("sql/001_create_schema.sql")

    # Read text and split it cleanly by semicolons
    raw_sql = schema_file.read_text()
    statements = raw_sql.split(";")

    with engine.begin() as conn:
        for statement in statements:
            clean_statement = statement.strip()

            # Skip empty entries caused by trailing semicolons
            if not clean_statement:
                continue

            # Execute every single SQL statement sequentially
            conn.execute(text(clean_statement))


if __name__ == "__main__":
    main()

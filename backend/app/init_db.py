from pathlib import Path

from app.database import get_connection


SCHEMA_PATH = Path(__file__).parent.parent / "sql" / "schema.sql"


def initialize_database():
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(schema_sql)

    print("Database schema is ready.")


if __name__ == "__main__":
    initialize_database()

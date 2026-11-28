from app.database import get_connection


def list_fruits():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, name, quantity_grams, created_at
                FROM fruits
                ORDER BY name;
                """
            )
            return cursor.fetchall()

def create_fruit(name: str, initial_quantity_grams: int):
    name = name.strip()

    if not name:
        raise ValueError("Fruit name cannot be empty")

    if initial_quantity_grams < 0:
        raise ValueError("Initial quantity cannot be negative")

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO fruits (name, quantity_grams)
                VALUES (%s, %s)
                RETURNING id, name, quantity_grams, created_at;
                """,
                (name, initial_quantity_grams),
            )
            return cursor.fetchone()
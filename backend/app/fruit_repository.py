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

def validate_stock_change(movement_type: str, quantity_grams: int):
    if movement_type not in ("receive", "dispatch"):
        raise ValueError("Movement type must be 'receive' or 'dispatch'")

    if quantity_grams <= 0:
        raise ValueError("Quantity must be greater than zero")


def change_stock(
    fruit_id: int,
    user_id: int,
    movement_type: str,
    quantity_grams: int,
    note: str = "",
):
    validate_stock_change(movement_type, quantity_grams)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT quantity_grams
                FROM fruits
                WHERE id = %s
                FOR UPDATE;
                """,
                (fruit_id,),
            )
            fruit = cursor.fetchone()

            if fruit is None:
                raise ValueError("Fruit not found")

            if movement_type == "dispatch" and fruit["quantity_grams"] < quantity_grams:
                raise ValueError("Insufficient stock")

            if movement_type == "receive":
                new_quantity = fruit["quantity_grams"] + quantity_grams
            else:
                new_quantity = fruit["quantity_grams"] - quantity_grams

            cursor.execute(
                """
                UPDATE fruits
                SET quantity_grams = %s
                WHERE id = %s
                RETURNING id, name, quantity_grams, created_at;
                """,
                (new_quantity, fruit_id),
            )
            updated_fruit = cursor.fetchone()

            cursor.execute(
                """
                INSERT INTO movements (
                    fruit_id, user_id, movement_type, quantity_grams, note
                )
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id, fruit_id, user_id, movement_type,
                          quantity_grams, note, created_at;
                """,
                (fruit_id, user_id, movement_type, quantity_grams, note.strip()),
            )
            movement = cursor.fetchone()

            return {"fruit": updated_fruit, "movement": movement}


def list_movements(limit: int = 100):
    if limit < 1:
        raise ValueError("Limit must be at least 1")

    limit = min(limit, 500)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    movements.id,
                    movements.fruit_id,
                    fruits.name AS fruit_name,
                    movements.user_id,
                    users.username AS performed_by,
                    movements.movement_type,
                    movements.quantity_grams,
                    movements.note,
                    movements.created_at
                FROM movements
                JOIN fruits ON fruits.id = movements.fruit_id
                JOIN users ON users.id = movements.user_id
                ORDER BY movements.created_at DESC, movements.id DESC
                LIMIT %s;
                """,
                (limit,),
            )
            return cursor.fetchall()


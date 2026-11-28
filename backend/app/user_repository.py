from app.database import get_connection
from app.security import hash_password, verify_password


def create_user(username: str, password: str, role: str = "operator"):
    username = username.strip()

    if len(username) < 3:
        raise ValueError("Username must have at least 3 characters")

    if len(password) < 8:
        raise ValueError("Password must have at least 8 characters")

    if role not in ("admin", "manager", "operator"):
        raise ValueError("Role must be admin, manager, or operator")

    password_hash = hash_password(password)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO users (username, password_hash, role)
                VALUES (%s, %s, %s)
                RETURNING id, username, role, created_at;
                """,
                (username, password_hash, role),
            )
            return cursor.fetchone()

def authenticate_user(username: str, password: str):
    username = username.strip()

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, username, password_hash, role
                FROM users
                WHERE username = %s;
                """,
                (username,),
            )
            user = cursor.fetchone()

    if user is None:
        return None

    if not verify_password(password, user["password_hash"]):
        return None

    user.pop("password_hash")
    return user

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

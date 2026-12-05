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

def get_user(user_id: int):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, username, role, created_at
                FROM users
                WHERE id = %s;
                """,
                (user_id,),
            )
            return cursor.fetchone()

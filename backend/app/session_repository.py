import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from app.database import get_connection


SESSION_DURATION_HOURS = 8


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(user_id: int):
    token = secrets.token_urlsafe(32)
    token_hash = _hash_token(token)
    expires_at = datetime.now(timezone.utc) + timedelta(
        hours=SESSION_DURATION_HOURS
    )

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO user_sessions (user_id, token_hash, expires_at)
                VALUES (%s, %s, %s)
                RETURNING id, user_id, expires_at, created_at;
                """,
                (user_id, token_hash, expires_at),
            )
            session = cursor.fetchone()

    return token, session


def get_user_by_token(token: str):
    if not token:
        return None

    token_hash = _hash_token(token)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT users.id, users.username, users.role
                FROM user_sessions
                JOIN users ON users.id = user_sessions.user_id
                WHERE user_sessions.token_hash = %s
                  AND user_sessions.revoked_at IS NULL
                  AND user_sessions.expires_at > CURRENT_TIMESTAMP;
                """,
                (token_hash,),
            )
            return cursor.fetchone()


def revoke_session(token: str) -> bool:
    if not token:
        return False

    token_hash = _hash_token(token)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE user_sessions
                SET revoked_at = CURRENT_TIMESTAMP
                WHERE token_hash = %s
                  AND revoked_at IS NULL;
                """,
                (token_hash,),
            )
            return cursor.rowcount == 1

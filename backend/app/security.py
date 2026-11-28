
import hashlib
import secrets
import hmac


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)

    password_hash = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=2**14,
        r=8,
        p=1,
    )

    return f"{salt.hex()}:{password_hash.hex()}"

def verify_password(password: str, stored_hash: str) -> bool:
    salt_hex, expected_hash_hex = stored_hash.split(":", 1)
    salt = bytes.fromhex(salt_hex)

    actual_hash = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=2**14,
        r=8,
        p=1,
    )

    return hmac.compare_digest(actual_hash.hex(), expected_hash_hex)

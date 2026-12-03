"""Argon2id password hashing and verification utilities."""

from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

_password_hash = PasswordHash((Argon2Hasher(),))


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hash.hash(password)


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored Argon2id hash.

    Returns False safely if the stored hash is empty, malformed, or invalid.
    """
    if not password or not stored_hash or not isinstance(stored_hash, str):
        return False
    try:
        return _password_hash.verify(password, stored_hash)
    except Exception:
        return False


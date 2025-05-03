"""Password hashing utilities using bcrypt via passlib."""

from __future__ import annotations

from passlib.context import CryptContext


class PasswordHasher:
    """Handles secure password hashing and verification.

    Uses bcrypt with automatic salt generation through passlib.
    """

    def __init__(self) -> None:
        self._context = CryptContext(schemes=["bcrypt"], deprecated="auto")

    def hash(self, password: str) -> str:
        """Hash a plaintext password and return the bcrypt digest."""
        return self._context.hash(password)

    def verify(self, password: str, hashed: str) -> bool:
        """Verify a plaintext password against a bcrypt hash."""
        return self._context.verify(password, hashed)

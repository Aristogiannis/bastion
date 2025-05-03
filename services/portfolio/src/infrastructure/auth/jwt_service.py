"""JWT token creation and validation service."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
from pydantic import BaseModel

from bastion_common.middleware.error_handler import AuthenticationError


class TokenPair(BaseModel):
    """Response model containing access and refresh tokens."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class JWTService:
    """Handles JWT creation, signing, and validation.

    Parameters
    ----------
    jwt_secret:
        The HMAC secret used to sign tokens.
    jwt_algorithm:
        The signing algorithm (default HS256).
    access_token_expire_minutes:
        Lifetime of access tokens in minutes.
    refresh_token_expire_days:
        Lifetime of refresh tokens in days.
    """

    def __init__(
        self,
        jwt_secret: str,
        jwt_algorithm: str = "HS256",
        access_token_expire_minutes: int = 15,
        refresh_token_expire_days: int = 7,
    ) -> None:
        self._secret = jwt_secret
        self._algorithm = jwt_algorithm
        self._access_expire_minutes = access_token_expire_minutes
        self._refresh_expire_days = refresh_token_expire_days

    def create_access_token(self, user_id: str, email: str) -> str:
        """Create a short-lived access token for API authentication."""
        now = datetime.now(timezone.utc)
        payload = {
            "sub": user_id,
            "email": email,
            "exp": now + timedelta(minutes=self._access_expire_minutes),
            "iat": now,
            "type": "access",
        }
        return jwt.encode(payload, self._secret, algorithm=self._algorithm)

    def create_refresh_token(self, user_id: str) -> str:
        """Create a long-lived refresh token for obtaining new access tokens."""
        now = datetime.now(timezone.utc)
        payload = {
            "sub": user_id,
            "exp": now + timedelta(days=self._refresh_expire_days),
            "iat": now,
            "type": "refresh",
        }
        return jwt.encode(payload, self._secret, algorithm=self._algorithm)

    def decode_token(self, token: str) -> dict:
        """Decode and validate a JWT, returning the payload.

        Raises
        ------
        AuthenticationError
            If the token is expired, malformed, or has an invalid signature.
        """
        try:
            payload = jwt.decode(
                token,
                self._secret,
                algorithms=[self._algorithm],
            )
            return payload
        except jwt.ExpiredSignatureError:
            raise AuthenticationError("Token has expired")
        except jwt.InvalidTokenError:
            raise AuthenticationError("Invalid token")

"""FastAPI dependency for extracting and validating the current user from JWT."""

from __future__ import annotations

from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from bastion_common.middleware.error_handler import AuthenticationError

from src.api.v1.dependencies import get_jwt_service, get_user_repository
from src.domain.models.user import User
from src.domain.repositories.user_repository import UserRepository
from src.infrastructure.auth.jwt_service import JWTService

_bearer_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
    jwt_service: JWTService = Depends(get_jwt_service),
    user_repo: UserRepository = Depends(get_user_repository),
) -> User:
    """Extract the JWT from the Authorization header, validate it, and return the user.

    Raises
    ------
    AuthenticationError
        If the token is missing, invalid, not an access token, or the
        user no longer exists.
    """
    token = credentials.credentials
    payload = jwt_service.decode_token(token)

    if payload.get("type") != "access":
        raise AuthenticationError("Invalid token type")

    user_id_str = payload.get("sub")
    if not user_id_str:
        raise AuthenticationError("Invalid token payload")

    try:
        user_id = UUID(user_id_str)
    except ValueError:
        raise AuthenticationError("Invalid token payload")

    user = await user_repo.get_by_id(user_id)
    if user is None:
        raise AuthenticationError("User not found")

    return user

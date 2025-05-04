"""Authentication use cases: register, login, and refresh tokens."""

from __future__ import annotations

from bastion_common.middleware.error_handler import AuthenticationError, ValidationError

from src.domain.models.user import User, UserCreate
from src.domain.repositories.user_repository import UserRepository
from src.infrastructure.auth.jwt_service import JWTService, TokenPair
from src.infrastructure.auth.password_hasher import PasswordHasher


class RegisterUserUseCase:
    """Registers a new user account.

    Validates email uniqueness, hashes the password, and persists
    the user entity.
    """

    def __init__(
        self,
        user_repository: UserRepository,
        password_hasher: PasswordHasher,
    ) -> None:
        self._repo = user_repository
        self._hasher = password_hasher

    async def execute(self, dto: UserCreate) -> User:
        """Create a new user from the registration DTO.

        Raises
        ------
        ValidationError
            If a user with the same email already exists.
        """
        if await self._repo.exists_by_email(dto.email):
            raise ValidationError("A user with this email already exists")

        user = User(
            email=dto.email,
            hashed_password=self._hasher.hash(dto.password),
            display_name=dto.display_name,
        )
        return await self._repo.save(user)


class LoginUserUseCase:
    """Authenticates a user and returns a JWT token pair.

    Validates the email/password combination and issues access + refresh
    tokens on success.
    """

    def __init__(
        self,
        user_repository: UserRepository,
        password_hasher: PasswordHasher,
        jwt_service: JWTService,
    ) -> None:
        self._repo = user_repository
        self._hasher = password_hasher
        self._jwt = jwt_service

    async def execute(self, email: str, password: str) -> TokenPair:
        """Authenticate with credentials and return a token pair.

        Raises
        ------
        AuthenticationError
            If the email is not found or the password is incorrect.
        """
        user = await self._repo.get_by_email(email)
        if user is None:
            raise AuthenticationError("Invalid email or password")

        if not self._hasher.verify(password, user.hashed_password):
            raise AuthenticationError("Invalid email or password")

        access_token = self._jwt.create_access_token(
            user_id=str(user.id),
            email=user.email,
        )
        refresh_token = self._jwt.create_refresh_token(user_id=str(user.id))

        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
        )


class RefreshTokenUseCase:
    """Issues a new token pair from a valid refresh token.

    Validates the refresh token and returns fresh access + refresh tokens.
    """

    def __init__(self, jwt_service: JWTService) -> None:
        self._jwt = jwt_service

    async def execute(self, refresh_token: str) -> TokenPair:
        """Exchange a refresh token for a new token pair.

        Raises
        ------
        AuthenticationError
            If the refresh token is invalid, expired, or not a refresh type.
        """
        payload = self._jwt.decode_token(refresh_token)

        if payload.get("type") != "refresh":
            raise AuthenticationError("Invalid token type")

        user_id = payload["sub"]

        access_token = self._jwt.create_access_token(
            user_id=user_id,
            email=payload.get("email", ""),
        )
        new_refresh_token = self._jwt.create_refresh_token(user_id=user_id)

        return TokenPair(
            access_token=access_token,
            refresh_token=new_refresh_token,
        )

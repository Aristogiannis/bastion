"""Authentication API routes: register, login, refresh."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr

from src.api.v1.dependencies import (
    get_login_use_case,
    get_refresh_use_case,
    get_register_use_case,
)
from src.application.use_cases.authenticate_user import (
    LoginUserUseCase,
    RefreshTokenUseCase,
    RegisterUserUseCase,
)
from src.domain.models.user import UserCreate, UserResponse
from src.infrastructure.auth.jwt_service import TokenPair

router = APIRouter(prefix="/auth", tags=["auth"])


# ------------------------------------------------------------------
# Request bodies
# ------------------------------------------------------------------


class LoginRequest(BaseModel):
    """Request body for the login endpoint."""

    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    """Request body for the token refresh endpoint."""

    refresh_token: str


# ------------------------------------------------------------------
# Endpoints
# ------------------------------------------------------------------


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(
    body: UserCreate,
    use_case: RegisterUserUseCase = Depends(get_register_use_case),
) -> UserResponse:
    """Register a new user account."""
    user = await use_case.execute(body)
    return UserResponse(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        created_at=user.created_at,
    )


@router.post("/login", response_model=TokenPair)
async def login(
    body: LoginRequest,
    use_case: LoginUserUseCase = Depends(get_login_use_case),
) -> TokenPair:
    """Authenticate with email and password to obtain a JWT token pair."""
    return await use_case.execute(email=body.email, password=body.password)


@router.post("/refresh", response_model=TokenPair)
async def refresh(
    body: RefreshRequest,
    use_case: RefreshTokenUseCase = Depends(get_refresh_use_case),
) -> TokenPair:
    """Exchange a refresh token for a new token pair."""
    return await use_case.execute(refresh_token=body.refresh_token)

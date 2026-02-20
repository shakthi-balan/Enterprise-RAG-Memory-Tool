"""Authentication service — register, login, current user."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictException, UnauthorizedException
from app.core.security import create_access_token, hash_password, verify_password
from app.repositories.user_repository import UserRepository
from app.schemas.auth import TokenResponse, UserResponse


class AuthService:
    def __init__(self, session: AsyncSession):
        self.repo = UserRepository(session)

    async def register_user(self, email: str, password: str, role: str = "user") -> UserResponse:
        if await self.repo.exists_by_email(email):
            raise ConflictException(f"User with email '{email}' already exists")

        hashed = hash_password(password)
        user = await self.repo.create(email=email, hashed_password=hashed, role=role)
        return UserResponse.model_validate(user)

    async def login_user(self, email: str, password: str) -> TokenResponse:
        user = await self.repo.get_by_email(email)
        if not user or not verify_password(password, user.hashed_password):
            raise UnauthorizedException("Invalid email or password")

        if not user.is_active:
            raise UnauthorizedException("Account is deactivated")

        token, expires_in = create_access_token(user_id=user.id, role=user.role)
        return TokenResponse(access_token=token, expires_in=expires_in)

    async def get_user_by_id(self, user_id: str) -> UserResponse:
        user = await self.repo.get_by_id(user_id)
        if not user:
            raise UnauthorizedException("User not found")
        return UserResponse.model_validate(user)

# ── Reference (original TODO — now implemented above) ──────────────────
# TODO (Milestone 2):
# - register_user(email, password, role) -> UserResponse
#     - Check if email already exists (raise 409)
#     - Hash password
#     - Create user via repository
#     - Return user response
#
# - login_user(email, password) -> TokenResponse
#     - Fetch user by email (raise 401 if not found)
#     - Verify password (raise 401 if mismatch)
#     - Generate JWT token with user_id and role
#     - Return token response
#
# - get_current_user(token) -> UserResponse
#     - Decode JWT token
#     - Fetch user by ID from token payload
#     - Return user response (raise 401 if invalid/expired)
#
# Dependencies: UserRepository, security utilities (hash, verify, JWT)
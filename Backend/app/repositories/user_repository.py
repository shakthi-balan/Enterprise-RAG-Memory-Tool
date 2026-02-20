"""User repository — data access layer for User model."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, email: str, hashed_password: str, role: str = "user") -> User:
        user = User(email=email, hashed_password=hashed_password, role=role)
        self.session.add(user)
        await self.session.flush()
        return user

    async def get_by_id(self, user_id: str) -> User | None:
        result = await self.session.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> User | None:
        result = await self.session.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def exists_by_email(self, email: str) -> bool:
        result = await self.session.execute(
            select(func.count()).select_from(User).where(User.email == email)
        )
        return result.scalar_one() > 0

    async def list_all(self, page: int = 1, per_page: int = 20) -> tuple[list[User], int]:
        # Count
        count_result = await self.session.execute(select(func.count()).select_from(User))
        total = count_result.scalar_one()

        # Paginated query
        offset = (page - 1) * per_page
        result = await self.session.execute(
            select(User).order_by(User.created_at.desc()).offset(offset).limit(per_page)
        )
        users = list(result.scalars().all())
        return users, total

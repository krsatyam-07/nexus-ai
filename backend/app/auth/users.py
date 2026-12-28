"""Local user records associated with authenticated Cognito users."""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.cognito import CurrentUser
from app.models.models import User


async def get_or_create_user(db: AsyncSession, current_user: CurrentUser) -> User:
    result = await db.execute(select(User).where(User.cognito_sub == current_user.sub))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(
            cognito_sub=current_user.sub,
            email=current_user.email,
            name=current_user.name,
        )
        db.add(user)
        await db.flush()
    return user

from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import ACCESS_TOKEN_COOKIE, decode_access_token
from app.db.database import get_session
from app.models import User
from app.models.enums import UserRole
from app.services.users import get_user_by_id


async def get_current_user_optional(
    access_token: str | None = Cookie(default=None, alias=ACCESS_TOKEN_COOKIE),
    session: AsyncSession = Depends(get_session),
) -> User | None:
    if not access_token:
        return None
    user_id = decode_access_token(access_token)
    if user_id is None:
        return None
    return await get_user_by_id(session, user_id)


async def get_current_user(
    user: User | None = Depends(get_current_user_optional),
) -> User:
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Je bent niet ingelogd",
        )
    return user


async def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Alleen voor beheerders",
        )
    return user
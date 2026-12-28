from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status

from app.db.session import SessionDep
from app.modules.users.models import User, UserRole


async def get_current_user(
    session: SessionDep, x_user_id: Annotated[str | None, Header()] = None
) -> User:
    """Identify the acting demo user. The role always comes from the database.

    This is not real authentication: anyone can send another user's ID.
    """
    try:
        user_id = UUID(x_user_id or "")
    except ValueError:
        user = None
    else:
        user = await session.get(User, user_id)
    if user is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, detail="X-User-Id must identify an existing user"
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_quality_engineer(user: CurrentUser) -> User:
    if user.role != UserRole.QUALITY_ENGINEER:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Only a Quality Engineer can do this")
    return user


QualityEngineer = Annotated[User, Depends(get_quality_engineer)]

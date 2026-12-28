from fastapi import APIRouter

from app.db.session import SessionDep
from app.modules.users import service
from app.modules.users.schemas import UserRead

router = APIRouter(prefix="/users", tags=["users"])


@router.get("")
async def list_users(session: SessionDep) -> list[UserRead]:
    """List the demo users. Open to everyone, because it is how a user is chosen."""
    return [UserRead.model_validate(user) for user in await service.list_users(session)]

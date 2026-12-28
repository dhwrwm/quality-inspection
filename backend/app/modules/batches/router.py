from fastapi import APIRouter

from app.db.session import SessionDep
from app.modules.batches import service
from app.modules.batches.schemas import BatchRead
from app.modules.users.dependencies import CurrentUser

router = APIRouter(prefix="/batches", tags=["batches"])


@router.get("")
async def list_batches(user: CurrentUser, session: SessionDep) -> list[BatchRead]:
    return [BatchRead.model_validate(batch) for batch in await service.list_batches(session)]

from typing import Annotated

from fastapi import APIRouter, Query

from app.db.session import SessionDep
from app.modules.dashboard import service
from app.modules.dashboard.schemas import Dashboard, DashboardQuery
from app.modules.users.dependencies import CurrentUser

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("")
async def get_dashboard(
    query: Annotated[DashboardQuery, Query()], user: CurrentUser, session: SessionDep
) -> Dashboard:
    """Summarise all inspections, or those of one batch. Any known user can view it."""
    return await service.get_dashboard(session, query)

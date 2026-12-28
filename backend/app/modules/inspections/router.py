from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from app.db.session import SessionDep
from app.modules.inspections import service
from app.modules.inspections.schemas import (
    InspectionCreate,
    InspectionDetail,
    InspectionPage,
    InspectionQuery,
    InspectionRead,
)
from app.modules.users.dependencies import CurrentUser, QualityEngineer

router = APIRouter(prefix="/inspections", tags=["inspections"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def submit_inspection(
    submission: InspectionCreate, engineer: QualityEngineer, session: SessionDep
) -> InspectionRead:
    try:
        return await service.submit_inspection(session, engineer, submission)
    except service.NotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except service.ConflictError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(error)) from error


@router.get("")
async def list_inspections(
    query: Annotated[InspectionQuery, Query()], user: CurrentUser, session: SessionDep
) -> InspectionPage:
    """List inspections, newest first. Any known user can view them."""
    return await service.list_inspections(session, query)


@router.get("/{inspection_id}")
async def get_inspection(
    inspection_id: UUID, user: CurrentUser, session: SessionDep
) -> InspectionDetail:
    try:
        return await service.get_inspection(session, inspection_id)
    except service.NotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(error)) from error

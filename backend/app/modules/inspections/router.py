from fastapi import APIRouter, HTTPException, status

from app.db.session import SessionDep
from app.modules.inspections import service
from app.modules.inspections.schemas import InspectionCreate, InspectionRead
from app.modules.users.dependencies import QualityEngineer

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

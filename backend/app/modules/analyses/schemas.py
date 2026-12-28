from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.modules.analyses.defects import DefectType
from app.modules.analyses.models import AnalysisStatus


class AnalysisRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    status: AnalysisStatus
    image_ref: str
    predicted_defect_type: DefectType | None
    confidence: float | None
    provider: str
    model: str
    error_code: str | None
    error_message: str | None
    created_at: datetime
    completed_at: datetime | None

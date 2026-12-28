from datetime import datetime
from typing import Annotated, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.modules.analyses.defects import DefectType
from app.modules.analyses.models import AiAnalysis
from app.modules.inspections.models import Inspection
from app.modules.users.models import User

# PostgreSQL text cannot contain NUL characters.
NO_NUL = r"^[^\x00]*$"
BatchId = Annotated[str, StringConstraints(max_length=50, pattern=NO_NUL)]


class InspectionCreate(BaseModel):
    # Rejects fields that the backend decides, such as was_overridden and inspector.
    model_config = ConfigDict(extra="forbid")

    ai_analysis_id: UUID
    batch_id: BatchId
    final_defect_type: DefectType
    comments: (
        Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000, pattern=NO_NUL)]
        | None
    ) = None

    @field_validator("comments")
    @classmethod
    def blank_is_none(cls, comments: str | None) -> str | None:
        return comments or None


class InspectionRead(BaseModel):
    id: UUID
    ai_analysis_id: UUID
    batch_id: str
    image_ref: str
    ai_predicted_defect_type: DefectType | None
    ai_confidence: float | None
    final_defect_type: DefectType
    was_overridden: bool | None
    comments: str | None
    inspector: str
    inspected_at: datetime

    @classmethod
    def from_records(cls, inspection: Inspection, analysis: AiAnalysis, inspector: User) -> Self:
        return cls(
            id=inspection.id,
            ai_analysis_id=analysis.id,
            batch_id=inspection.batch_id,
            image_ref=analysis.image_ref,
            ai_predicted_defect_type=analysis.predicted_defect_type,
            ai_confidence=analysis.confidence,
            final_defect_type=inspection.final_defect_type,
            was_overridden=inspection.was_overridden,
            comments=inspection.comments,
            inspector=inspector.name,
            inspected_at=inspection.inspected_at,
        )


class InspectionDetail(InspectionRead):
    ai_provider: str
    ai_model: str

    @classmethod
    def from_records(cls, inspection: Inspection, analysis: AiAnalysis, inspector: User) -> Self:
        summary = InspectionRead.from_records(inspection, analysis, inspector)
        return cls(**summary.model_dump(), ai_provider=analysis.provider, ai_model=analysis.model)


class InspectionQuery(BaseModel):
    # Rejects misspelled filters, which would otherwise return unfiltered results.
    model_config = ConfigDict(extra="forbid")

    defect_type: DefectType | None = None
    batch_id: BatchId | None = None
    limit: int = Field(default=20, ge=1, le=100)
    # The upper bound keeps the value within PostgreSQL's range.
    offset: int = Field(default=0, ge=0, le=1_000_000)


class InspectionPage(BaseModel):
    items: list[InspectionRead]
    # All inspections matching the filters, not only those on this page.
    total: int

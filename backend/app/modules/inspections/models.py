from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.enums import enum_column
from app.modules.inspections.defects import DefectType


class AnalysisStatus(StrEnum):
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class AiAnalysis(Base):
    """One AI call and its original prediction. Human decisions never change it."""

    __tablename__ = "ai_analyses"
    __table_args__ = (
        CheckConstraint(
            "(status = 'succeeded') = (predicted_defect_type IS NOT NULL)",
            name="prediction_matches_status",
        ),
        CheckConstraint("confidence BETWEEN 0 AND 1", name="confidence_range"),
        CheckConstraint(
            "confidence IS NULL OR status = 'succeeded'", name="confidence_requires_success"
        ),
        CheckConstraint(
            "(status = 'pending') = (completed_at IS NULL)", name="completed_at_matches_status"
        ),
        CheckConstraint(
            "(status = 'failed') = (error_code IS NOT NULL)"
            " AND (status = 'failed' OR error_message IS NULL)",
            name="error_matches_status",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    image_ref: Mapped[str] = mapped_column(Text)
    uploaded_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    status: Mapped[AnalysisStatus] = mapped_column(
        enum_column(AnalysisStatus, name="status"), default=AnalysisStatus.PENDING
    )
    predicted_defect_type: Mapped[DefectType | None] = mapped_column(
        enum_column(DefectType, name="predicted_defect_type")
    )
    confidence: Mapped[float | None]
    provider: Mapped[str] = mapped_column(String(100))
    model: Mapped[str] = mapped_column(String(100))
    # none_as_null: store None as SQL NULL, not as a JSON null value.
    raw_response: Mapped[Any | None] = mapped_column(JSONB(none_as_null=True))
    error_code: Mapped[str | None] = mapped_column(String(100))
    error_message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    completed_at: Mapped[datetime | None]


class Inspection(Base):
    """The engineer's decision on one analysis. Immutable after submission."""

    __tablename__ = "inspections"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    # Unique: of two simultaneous submissions for one analysis, the second fails.
    ai_analysis_id: Mapped[UUID] = mapped_column(ForeignKey("ai_analyses.id"), unique=True)
    batch_id: Mapped[str] = mapped_column(ForeignKey("batches.id"))
    final_defect_type: Mapped[DefectType] = mapped_column(
        enum_column(DefectType, name="final_defect_type")
    )
    # NULL when the analysis failed, because there was no prediction to accept or override.
    was_overridden: Mapped[bool | None]
    comments: Mapped[str | None] = mapped_column(Text)
    inspector_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    inspected_at: Mapped[datetime] = mapped_column(server_default=func.now())

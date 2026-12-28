from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.enums import enum_column
from app.modules.analyses.defects import DefectType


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

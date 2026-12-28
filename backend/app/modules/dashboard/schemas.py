from pydantic import BaseModel, ConfigDict

from app.modules.analyses.defects import DefectType
from app.modules.inspections.schemas import BatchId


class DashboardQuery(BaseModel):
    # Rejects misspelled filters, which would otherwise return figures for all batches.
    model_config = ConfigDict(extra="forbid")

    batch_id: BatchId | None = None


class Dashboard(BaseModel):
    """Rates are percentages, or None when there is nothing to measure."""

    total_inspected: int
    passed: int
    rejected: int
    defect_rate: float | None
    # The two counts behind the acceptance rate.
    ai_accepted: int
    ai_predictions: int
    ai_acceptance_rate: float | None
    defect_breakdown: dict[DefectType, int]

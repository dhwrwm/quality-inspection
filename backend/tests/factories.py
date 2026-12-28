from datetime import UTC, datetime

from app.main import app
from app.modules.analyses.defects import DefectType
from app.modules.analyses.models import AiAnalysis, AnalysisStatus
from app.modules.inspections.models import Inspection
from app.seed import USERS


async def save_inspection(
    final: DefectType,
    prediction: DefectType | None,
    batch_id: str = "BATCH-001",
    image_ref: str = "unit.jpg",
    inspected_at: datetime | None = None,
) -> None:
    """Commit an inspection with its analysis. No prediction means that the AI call failed."""
    now = datetime.now(UTC)
    analysis = AiAnalysis(
        image_ref=image_ref,
        uploaded_by=USERS[0]["id"],
        provider="fake",
        model="fake-1",
        status=AnalysisStatus.SUCCEEDED if prediction else AnalysisStatus.FAILED,
        predicted_defect_type=prediction,
        error_code=None if prediction else "timeout",
        completed_at=now,
    )
    async with app.state.session_factory.begin() as session:
        session.add(analysis)
        await session.flush()
        session.add(
            Inspection(
                ai_analysis_id=analysis.id,
                batch_id=batch_id,
                final_defect_type=final,
                was_overridden=final != prediction if prediction else None,
                inspector_id=USERS[0]["id"],
                inspected_at=inspected_at or now,
            )
        )

"""Adds example inspections with photos, on top of the seed: python -m app.demo_data

Safe to run repeatedly. The predictions are made up and stored with the provider "demo", so they
cannot be mistaken for real ones.
"""

import asyncio
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import NamedTuple
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.db.session import create_engine, create_session_factory
from app.modules.analyses.defects import DefectType
from app.modules.analyses.images import ImageStore
from app.modules.analyses.models import AiAnalysis, AnalysisStatus
from app.modules.analyses.vision import VisionErrorCode
from app.modules.inspections.models import Inspection
from app.modules.inspections.service import derive_was_overridden
from app.seed import USERS, seed

# Computer-generated pictures of the two seeded products, named <batch>-<defect>.jpg.
PHOTOS = Path(__file__).parent / "demo_photos"
SCRATCH, DENT, PAINT_ISSUE, MISSING_COMPONENT, NO_DEFECT = DefectType


class Example(NamedTuple):
    batch_id: str
    predicted: DefectType | None  # None: the AI call failed.
    confidence: float | None
    final: DefectType
    comments: str | None = None


# Newest first.
EXAMPLES = [
    Example("BATCH-001", MISSING_COMPONENT, 0.94, MISSING_COMPONENT, "Front right bolt is absent."),
    Example("BATCH-001", NO_DEFECT, 0.97, NO_DEFECT),
    Example("BATCH-001", None, None, SCRATCH, "Classified by hand, the AI did not answer."),
    Example("BATCH-001", NO_DEFECT, 0.58, DENT, "Shallow dent, only visible from the side."),
    Example("BATCH-001", SCRATCH, 0.88, SCRATCH),
    Example("BATCH-001", NO_DEFECT, 0.95, NO_DEFECT),
    # BATCH-002 is the assignment's worked example: 10 inspected, 6 passed, 4 rejected, a defect
    # rate of 40% and an AI acceptance rate of 80%.
    Example("BATCH-002", NO_DEFECT, 0.96, NO_DEFECT),
    Example("BATCH-002", DENT, 0.83, PAINT_ISSUE, "Discoloration near the hole, not a dent."),
    Example("BATCH-002", NO_DEFECT, 0.93, NO_DEFECT),
    Example("BATCH-002", SCRATCH, 0.91, SCRATCH),
    Example("BATCH-002", NO_DEFECT, 0.98, NO_DEFECT),
    Example("BATCH-002", SCRATCH, 0.54, NO_DEFECT, "Reflection of the lamp, not a scratch."),
    Example("BATCH-002", DENT, 0.89, DENT),
    Example("BATCH-002", NO_DEFECT, 0.95, NO_DEFECT),
    Example("BATCH-002", DENT, 0.79, DENT, "Lower left of the opening."),
    Example("BATCH-002", NO_DEFECT, 0.92, NO_DEFECT),
]


async def add_demo_data(session: AsyncSession, upload_dir: Path) -> None:
    """Insert missing examples and leave existing rows unchanged. The caller commits."""
    await seed(session)
    images = ImageStore(upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now(UTC)
    engineer_id = USERS[0]["id"]

    analyses, inspections = [], []
    for number, example in enumerate(EXAMPLES):
        photo = f"{example.batch_id}-{example.final.replace(' ', '-')}.jpg".lower()
        image_ref = f"demo-{photo}"
        shutil.copyfile(PHOTOS / photo, images.path(image_ref))

        # Fixed IDs, so that a second run finds the same rows.
        analysis_id = uuid5(NAMESPACE_URL, f"demo-photo-analysis-{number}")
        inspected_at = now - timedelta(hours=3 * number + 1)
        failed = example.predicted is None
        analyses.append(
            {
                "id": analysis_id,
                "image_ref": image_ref,
                "uploaded_by": engineer_id,
                "status": AnalysisStatus.FAILED if failed else AnalysisStatus.SUCCEEDED,
                "predicted_defect_type": example.predicted,
                "confidence": example.confidence,
                "provider": "demo",
                "model": "demo",
                "error_code": VisionErrorCode.TIMEOUT if failed else None,
                "error_message": "The AI took too long to answer" if failed else None,
                "created_at": inspected_at - timedelta(minutes=1),
                "completed_at": inspected_at - timedelta(seconds=55),
            }
        )
        inspections.append(
            {
                "id": uuid5(NAMESPACE_URL, f"demo-photo-inspection-{number}"),
                "ai_analysis_id": analysis_id,
                "batch_id": example.batch_id,
                "final_defect_type": example.final,
                "was_overridden": derive_was_overridden(example.predicted, example.final),
                "comments": example.comments,
                "inspector_id": engineer_id,
                "inspected_at": inspected_at,
            }
        )
    for model, rows in ((AiAnalysis, analyses), (Inspection, inspections)):
        await session.execute(
            insert(model).values(rows).on_conflict_do_nothing(index_elements=[model.id])
        )


async def main() -> None:
    settings = Settings()
    engine = create_engine(settings.database_url)
    try:
        # begin() commits on success and rolls back on error.
        async with create_session_factory(engine).begin() as session:
            await add_demo_data(session, settings.upload_dir)
    finally:
        await engine.dispose()
    print(f"Demo data complete: {len(EXAMPLES)} example inspections.")


if __name__ == "__main__":
    asyncio.run(main())

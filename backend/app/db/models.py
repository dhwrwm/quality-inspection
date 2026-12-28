"""Imports every module's models, so that Base.metadata is complete for Alembic.

A model missing from this file is invisible to migrations.
"""

from app.db.base import Base
from app.modules.analyses.models import AiAnalysis
from app.modules.batches.models import Batch
from app.modules.inspections.models import Inspection
from app.modules.users.models import User

__all__ = ["AiAnalysis", "Base", "Batch", "Inspection", "User"]

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Batch(Base):
    __tablename__ = "batches"

    # The business identifier, e.g. BATCH-001, so it is supplied and never generated.
    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    product_name: Mapped[str] = mapped_column(String(200))
    production_line: Mapped[str] = mapped_column(String(100))

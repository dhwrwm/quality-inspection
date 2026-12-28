from enum import StrEnum
from uuid import UUID, uuid4

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.enums import enum_column


class UserRole(StrEnum):
    QUALITY_ENGINEER = "QUALITY_ENGINEER"
    PRODUCTION_SUPERVISOR = "PRODUCTION_SUPERVISOR"


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(200))
    role: Mapped[UserRole] = mapped_column(enum_column(UserRole, name="role"))

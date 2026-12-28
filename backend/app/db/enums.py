from enum import StrEnum

from sqlalchemy import Enum


def enum_column(enum_class: type[StrEnum], name: str) -> Enum:
    """Store an enum's values as VARCHAR, restricted by a CHECK constraint.

    `name` becomes part of the constraint name: ck_<table>_<name>.
    """
    return Enum(
        enum_class,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=32,
        # SQLAlchemy stores member names by default, not their values.
        values_callable=lambda members: [member.value for member in members],
    )

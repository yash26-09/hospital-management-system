import uuid

from sqlalchemy import Index, String, func, text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Medicine(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    """The clinic's own medicine list, offered as suggestions in Rx columns.

    A prescription stores the medicine as TEXT, never a foreign key to this
    table: what the doctor wrote must stay exactly as written even if the list
    entry is later renamed or removed. This table only saves typing.
    """

    __tablename__ = "medicines"

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    generic_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # Tablet / Capsule / Syrup ... - validated by the API, a plain string here so
    # adding a form never needs a migration.
    dosage_form: Mapped[str] = mapped_column(String(32), nullable=False, default="Tablet")
    strength: Mapped[str | None] = mapped_column(String(64), nullable=True)

    created_by_id: Mapped[uuid.UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)

    __table_args__ = (
        # The picker searches as the doctor types: ILIKE '%...%' on both names.
        Index(
            "ix_medicines_name_trgm",
            "name",
            postgresql_using="gin",
            postgresql_ops={"name": "gin_trgm_ops"},
        ),
        Index(
            "ix_medicines_generic_name_trgm",
            "generic_name",
            postgresql_using="gin",
            postgresql_ops={"generic_name": "gin_trgm_ops"},
        ),
        # One live entry per name + form + strength, ignoring case.
        Index(
            "uq_medicines_live_name_form_strength",
            func.lower(text("name")),
            "dosage_form",
            func.lower(func.coalesce(text("strength"), "")),
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )

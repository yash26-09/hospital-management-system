import uuid
from datetime import date

from sqlalchemy import Date, Enum, Index, Integer, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import Sex


class Patient(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "patients"

    # Human-facing registration number printed on the paper case paper.
    mrn: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)

    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    sex: Mapped[Sex | None] = mapped_column(
        Enum(Sex, name="sex", native_enum=False, length=16), nullable=True
    )
    date_of_birth: Mapped[date | None] = mapped_column(Date, nullable=True)
    # The paper forms record "Age / Years" far more often than a DOB, so keep both.
    age_years: Mapped[int | None] = mapped_column(Integer, nullable=True)

    phone: Mapped[str | None] = mapped_column(String(32), index=True, nullable=True)
    # 12 digits, no spaces.
    aadhaar_number: Mapped[str | None] = mapped_column(String(12), nullable=True)
    # Only from case papers filled before the full number was collected.
    aadhaar_last4: Mapped[str | None] = mapped_column(String(4), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)

    guardian_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    guardian_relation: Mapped[str | None] = mapped_column(String(64), nullable=True)
    guardian_phone: Mapped[str | None] = mapped_column(String(32), nullable=True)

    blood_group: Mapped[str | None] = mapped_column(String(8), nullable=True)
    # Free-form extras that don't deserve a column yet (occupation, religion, referred_by...).
    extra: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default=text("'{}'::jsonb"))

    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), nullable=True, index=True
    )

    # Trigram index so the "search by name" box stays fast with ILIKE '%...%'.
    # Requires the pg_trgm extension (created in the initial migration).
    __table_args__ = (
        Index(
            "ix_patients_full_name_trgm",
            "full_name",
            postgresql_using="gin",
            postgresql_ops={"full_name": "gin_trgm_ops"},
        ),
    )

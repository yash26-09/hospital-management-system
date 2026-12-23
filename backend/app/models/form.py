import uuid

from sqlalchemy import (
    Boolean,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import FormInstanceStatus


class FormSchema(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    """One row per (form key, version). Adding a new paper form = inserting a row here.

    `definition` holds the full JSON schema the generic renderer reads; there is
    deliberately no per-form table or per-form frontend component.
    """

    __tablename__ = "form_schemas"

    key: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    title_mr: Mapped[str | None] = mapped_column(String(255), nullable=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False, default="general")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    definition: Mapped[dict] = mapped_column(JSONB, nullable=False)

    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    # True for the photo/video + childbirth-recording consents: signing one of these
    # unlocks the media upload flow for the patient.
    unlocks_media: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    instances: Mapped[list["FormInstance"]] = relationship(back_populates="schema")

    @property
    def opened_by_choice(self) -> bool:
        """Hidden from the "pick a form" list; reached only via a branch choice.

        Read from the definition rather than stored as a column - it is a
        property of the form's design, and schemas already version themselves.
        """
        return bool((self.definition or {}).get("opened_by_choice", False))

    @property
    def next_forms(self) -> list[dict]:
        """Branches offered after this form is submitted."""
        return list((self.definition or {}).get("next_forms") or [])

    __table_args__ = (UniqueConstraint("key", "version", name="uq_form_schemas_key_version"),)


class FormInstance(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    """A filled form. All answers live in one JSONB column - no per-form tables."""

    __tablename__ = "form_instances"

    #: Human-readable casepaper number shown in the ledger: `CP-2026-00125`.
    #: Drawn from a Postgres sequence rather than a COUNT, because casepapers are
    #: created far more often than patients and two concurrent saves must not
    #: race onto the same number.
    ref: Mapped[str] = mapped_column(String(24), unique=True, index=True, nullable=False)

    patient_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("patients.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    form_schema_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("form_schemas.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    # Denormalised so a patient's timeline can be rendered without joining schemas.
    form_key: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    form_version: Mapped[int] = mapped_column(Integer, nullable=False)

    data: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default=text("'{}'::jsonb"))

    status: Mapped[FormInstanceStatus] = mapped_column(
        Enum(FormInstanceStatus, name="form_instance_status", native_enum=False, length=16),
        nullable=False,
        default=FormInstanceStatus.draft,
    )

    created_by_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    updated_by_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    schema: Mapped[FormSchema] = relationship(back_populates="instances", lazy="selectin")

    __table_args__ = (
        Index("ix_form_instances_patient_created", "patient_id", "created_at"),
        Index("ix_form_instances_data_gin", "data", postgresql_using="gin"),
    )

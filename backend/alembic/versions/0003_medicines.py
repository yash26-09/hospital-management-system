"""medicines - the clinic's own medicine list for the Rx picker

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "medicines",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("generic_name", sa.String(length=255), nullable=True),
        sa.Column("dosage_form", sa.String(length=32), nullable=False),
        sa.Column("strength", sa.String(length=64), nullable=True),
        sa.Column("created_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_medicines"),
    )
    op.create_index("ix_medicines_deleted_at", "medicines", ["deleted_at"])
    # pg_trgm was created in 0001; these keep the as-you-type search fast.
    op.create_index(
        "ix_medicines_name_trgm",
        "medicines",
        ["name"],
        postgresql_using="gin",
        postgresql_ops={"name": "gin_trgm_ops"},
    )
    op.create_index(
        "ix_medicines_generic_name_trgm",
        "medicines",
        ["generic_name"],
        postgresql_using="gin",
        postgresql_ops={"generic_name": "gin_trgm_ops"},
    )
    # One live entry per name + form + strength, case-insensitive. Partial, so a
    # removed medicine can be added again.
    op.execute(
        "CREATE UNIQUE INDEX uq_medicines_live_name_form_strength ON medicines "
        "(lower(name), dosage_form, lower(coalesce(strength, ''))) WHERE deleted_at IS NULL"
    )


def downgrade() -> None:
    op.drop_table("medicines")

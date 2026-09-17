"""form_instances.ref - the human casepaper number shown in the ledger

Revision ID: 0002
Revises: 0001
Create Date: 2026-09-17
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # A sequence, not a COUNT(*): casepapers are created far more often than
    # patients, so two concurrent saves would otherwise race onto one number.
    op.execute("CREATE SEQUENCE IF NOT EXISTS form_instance_ref_seq START 1")

    op.add_column("form_instances", sa.Column("ref", sa.String(length=24), nullable=True))

    # Backfill oldest-first so existing casepapers keep their chronological order.
    op.execute(
        """
        WITH ordered AS (
            SELECT id, row_number() OVER (ORDER BY created_at, id) AS rn, created_at
            FROM form_instances
        )
        UPDATE form_instances fi
        SET ref = 'CP-' || to_char(ordered.created_at, 'YYYY') || '-'
                  || lpad(ordered.rn::text, 5, '0')
        FROM ordered
        WHERE fi.id = ordered.id
        """
    )
    # Move the sequence past whatever the backfill consumed.
    op.execute(
        "SELECT setval('form_instance_ref_seq', GREATEST((SELECT count(*) FROM form_instances), 1))"
    )

    op.alter_column("form_instances", "ref", nullable=False)
    op.create_index("ix_form_instances_ref", "form_instances", ["ref"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_form_instances_ref", table_name="form_instances")
    op.drop_column("form_instances", "ref")
    op.execute("DROP SEQUENCE IF EXISTS form_instance_ref_seq")

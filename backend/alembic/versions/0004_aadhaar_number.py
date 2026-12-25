"""patients.aadhaar_number - the full 12-digit number

`aadhaar_last4` stays: older case papers still write it, and four digits cannot
be turned into twelve.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-25
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("patients", sa.Column("aadhaar_number", sa.String(length=12), nullable=True))


def downgrade() -> None:
    op.drop_column("patients", "aadhaar_number")

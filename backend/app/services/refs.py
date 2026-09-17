"""Human-readable record numbers.

Staff quote these over the phone and write them on paper, so they have to be
short, ordered and unique. Casepaper numbers come from a Postgres sequence
rather than a COUNT(*), because two people saving at once must not land on the
same number.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

CASEPAPER_SEQUENCE = "form_instance_ref_seq"


async def next_casepaper_ref(db: AsyncSession) -> str:
    """`CP-2026-00125`. The counter runs continuously; only the year label rolls."""
    number = await db.scalar(text(f"SELECT nextval('{CASEPAPER_SEQUENCE}')"))
    return f"CP-{datetime.now(UTC):%Y}-{int(number):05d}"

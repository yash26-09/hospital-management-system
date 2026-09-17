"""Append-only activity log.

Written from every route that touches a patient record. Deliberately never
raises into the request path: an audit write failing must not fail a save.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditAction, AuditLog, User

logger = logging.getLogger(__name__)


def request_context(request: Request | None) -> dict[str, str | None]:
    if request is None:
        return {"ip_address": None, "user_agent": None}
    forwarded = request.headers.get("x-forwarded-for")
    ip = (
        forwarded.split(",")[0].strip()
        if forwarded
        else (request.client.host if request.client else None)
    )
    return {"ip_address": ip, "user_agent": request.headers.get("user-agent", "")[:512]}


async def record(
    db: AsyncSession,
    *,
    action: AuditAction,
    entity_type: str,
    entity_id: uuid.UUID | None = None,
    patient_id: uuid.UUID | None = None,
    actor: User | None = None,
    request: Request | None = None,
    detail: dict[str, Any] | None = None,
) -> None:
    try:
        context = request_context(request)
        db.add(
            AuditLog(
                actor_id=actor.id if actor else None,
                actor_email=actor.email if actor else None,
                action=action,
                entity_type=entity_type,
                entity_id=entity_id,
                patient_id=patient_id,
                detail=detail or {},
                **context,
            )
        )
        await db.flush()
    except Exception:  # pragma: no cover - auditing must never break a request
        logger.exception("failed to write audit log for %s %s", action, entity_type)

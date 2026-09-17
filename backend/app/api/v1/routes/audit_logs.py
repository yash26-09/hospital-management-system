"""Read-only activity log. Exists now so the future admin panel has data to show."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select

from app.api.deps import AdminUser, DbSession
from app.models import AuditAction, AuditLog
from app.schemas.common import Page

router = APIRouter(prefix="/audit-logs", tags=["audit"])


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    actor_id: uuid.UUID | None
    actor_email: str | None
    action: AuditAction
    entity_type: str
    entity_id: uuid.UUID | None
    patient_id: uuid.UUID | None
    ip_address: str | None
    detail: dict
    created_at: datetime


@router.get("", response_model=Page[AuditLogOut])
async def list_audit_logs(
    db: DbSession,
    _: AdminUser,
    patient_id: uuid.UUID | None = None,
    actor_id: uuid.UUID | None = None,
    entity_type: str | None = None,
    action: AuditAction | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> Page[AuditLogOut]:
    stmt = select(AuditLog)
    if patient_id:
        stmt = stmt.where(AuditLog.patient_id == patient_id)
    if actor_id:
        stmt = stmt.where(AuditLog.actor_id == actor_id)
    if entity_type:
        stmt = stmt.where(AuditLog.entity_type == entity_type)
    if action:
        stmt = stmt.where(AuditLog.action == action)

    total = await db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = await db.scalars(stmt.order_by(AuditLog.created_at.desc()).limit(limit).offset(offset))
    return Page(
        items=[AuditLogOut.model_validate(r) for r in rows], total=total, limit=limit, offset=offset
    )

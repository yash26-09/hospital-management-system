"""The Casepaper Ledger.

A "casepaper" is a `form_instance` seen from the front desk: one filled sheet for
one patient on one date. This module is the read side - creating and editing a
casepaper still goes through `/form-instances`, which owns validation.

Everything the ledger table renders is produced by ONE joined query. A ledger
that fans out into a request per row is the classic way these screens get slow,
and it never ships the `data` JSONB.
"""

from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import Date, String, cast, func, or_, select

from app.api.deps import ClinicalUser, DbSession
from app.models import (
    AuditLog,
    FormInstance,
    FormInstanceStatus,
    FormSchema,
    MediaAsset,
    Patient,
    User,
)
from app.schemas.common import Page
from app.schemas.form import CasepaperHistoryEntry, CasepaperRow

router = APIRouter(prefix="/casepapers", tags=["casepapers"])

#: The pad prints a visit date; fall back to when the record was opened.
VISIT_DATE = func.coalesce(
    cast(func.nullif(FormInstance.data["visit_date"].astext, ""), Date),
    cast(FormInstance.created_at, Date),
)


def _base_query():
    """form_instance + patient + author + schema, joined once."""
    return (
        select(
            FormInstance.id,
            FormInstance.ref,
            FormInstance.patient_id,
            Patient.full_name.label("patient_name"),
            Patient.mrn.label("patient_mrn"),
            VISIT_DATE.label("visit_date"),
            func.coalesce(func.nullif(User.full_name, ""), User.email, "Unassigned").label(
                "doctor_name"
            ),
            FormSchema.category.label("case_type"),
            FormInstance.form_key,
            FormSchema.title.label("form_title"),
            FormInstance.status,
            FormInstance.created_at,
            FormInstance.updated_at,
        )
        .join(Patient, Patient.id == FormInstance.patient_id)
        .join(FormSchema, FormSchema.id == FormInstance.form_schema_id)
        .outerjoin(User, User.id == FormInstance.created_by_id)
        .where(FormInstance.deleted_at.is_(None), Patient.deleted_at.is_(None))
    )


@router.get("", response_model=Page[CasepaperRow])
async def list_casepapers(
    db: DbSession,
    _: ClinicalUser,
    q: str | None = Query(default=None, description="Casepaper no., patient name or MRN"),
    date_from: date | None = None,
    date_to: date | None = None,
    case_type: str | None = Query(default=None, description="Form category, e.g. opd"),
    status_filter: FormInstanceStatus | None = Query(default=None, alias="status"),
    doctor_id: uuid.UUID | None = None,
    patient_id: uuid.UUID | None = None,
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> Page[CasepaperRow]:
    stmt = _base_query()

    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                FormInstance.ref.ilike(pattern),
                Patient.full_name.ilike(pattern),
                Patient.mrn.ilike(pattern),
                cast(FormSchema.title, String).ilike(pattern),
            )
        )
    if date_from:
        stmt = stmt.where(VISIT_DATE >= date_from)
    if date_to:
        stmt = stmt.where(VISIT_DATE <= date_to)
    if case_type:
        stmt = stmt.where(FormSchema.category == case_type)
    if status_filter:
        stmt = stmt.where(FormInstance.status == status_filter)
    if doctor_id:
        stmt = stmt.where(FormInstance.created_by_id == doctor_id)
    if patient_id:
        stmt = stmt.where(FormInstance.patient_id == patient_id)

    total = await db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = await db.execute(
        stmt.order_by(VISIT_DATE.desc(), FormInstance.created_at.desc()).limit(limit).offset(offset)
    )
    return Page(
        items=[CasepaperRow.model_validate(row) for row in rows.mappings()],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/case-types", response_model=list[str])
async def list_case_types(db: DbSession, _: ClinicalUser) -> list[str]:
    """Populates the Case Type filter from the schemas that actually exist."""
    rows = await db.scalars(
        select(FormSchema.category).where(FormSchema.deleted_at.is_(None)).distinct()
    )
    return sorted(rows)


@router.get("/{casepaper_id}/history", response_model=list[CasepaperHistoryEntry])
async def casepaper_history(
    casepaper_id: uuid.UUID, db: DbSession, _: ClinicalUser
) -> list[CasepaperHistoryEntry]:
    """The History tab.

    Scoped to one casepaper (and its media), so clinical staff can see who
    touched a record without the admin-only, clinic-wide audit log.
    """
    instance = await db.get(FormInstance, casepaper_id)
    if instance is None or instance.deleted_at is not None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Casepaper not found")

    media_ids = (
        select(MediaAsset.id).where(MediaAsset.form_instance_id == casepaper_id).scalar_subquery()
    )
    rows = await db.execute(
        select(
            AuditLog.id,
            AuditLog.action,
            AuditLog.entity_type,
            User.full_name.label("actor_name"),
            AuditLog.actor_email,
            AuditLog.detail,
            AuditLog.created_at,
        )
        .outerjoin(User, User.id == AuditLog.actor_id)
        .where(
            or_(
                AuditLog.entity_id == casepaper_id,
                AuditLog.entity_id.in_(media_ids),
            )
        )
        .order_by(AuditLog.created_at.desc())
        .limit(100)
    )
    return [CasepaperHistoryEntry.model_validate(row) for row in rows.mappings()]

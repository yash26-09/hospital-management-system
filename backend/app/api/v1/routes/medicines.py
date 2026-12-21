"""The clinic's medicine list - what the Rx picker suggests as the doctor types.

Anyone clinical can search it and add to it (a new medicine often turns up
mid-consultation). Editing and removing entries is for the doctor (and admin),
because a bad edit changes what every later pick inserts. Removal is a soft
delete; prescriptions already written keep their text regardless.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Query, Request, status
from sqlalchemy import case, func, or_, select
from sqlalchemy.exc import IntegrityError

from app.api.deps import ClinicalUser, DbSession, DoctorUser
from app.models import AuditAction, Medicine
from app.schemas.common import Page
from app.schemas.medicine import MedicineCreate, MedicineOut, MedicineUpdate
from app.services import audit

router = APIRouter(prefix="/medicines", tags=["medicines"])


def _escape_like(term: str) -> str:
    """Typed text is matched literally - `%` or `_` in a name are not wildcards."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@router.get("", response_model=Page[MedicineOut])
async def search_medicines(
    db: DbSession,
    _: ClinicalUser,
    q: str | None = Query(default=None, max_length=100, description="Name or generic name"),
    limit: int = Query(20, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> Page[MedicineOut]:
    stmt = select(Medicine).where(Medicine.deleted_at.is_(None))
    order = [func.lower(Medicine.name), Medicine.dosage_form, Medicine.strength]

    term = " ".join((q or "").split())
    if term:
        escaped = _escape_like(term)
        anywhere = f"%{escaped}%"
        stmt = stmt.where(
            or_(
                Medicine.name.ilike(anywhere, escape="\\"),
                Medicine.generic_name.ilike(anywhere, escape="\\"),
            )
        )
        # "para" should list Paracetamol before Sulphasalazine-paracetamol.
        starts = case(
            (Medicine.name.ilike(f"{escaped}%", escape="\\"), 0),
            (Medicine.generic_name.ilike(f"{escaped}%", escape="\\"), 1),
            else_=2,
        )
        order = [starts, *order]

    total = await db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = await db.scalars(stmt.order_by(*order).limit(limit).offset(offset))
    return Page(
        items=[MedicineOut.model_validate(r) for r in rows], total=total, limit=limit, offset=offset
    )


async def _flush_or_409(db) -> None:
    try:
        await db.flush()
    except IntegrityError as exc:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "That medicine is already in the list (same name, form and strength)",
        ) from exc


@router.post("", response_model=MedicineOut, status_code=status.HTTP_201_CREATED)
async def add_medicine(
    payload: MedicineCreate, db: DbSession, actor: ClinicalUser, request: Request
) -> MedicineOut:
    medicine = Medicine(**payload.model_dump(), created_by_id=actor.id)
    db.add(medicine)
    await _flush_or_409(db)
    await audit.record(
        db,
        action=AuditAction.create,
        entity_type="medicine",
        entity_id=medicine.id,
        actor=actor,
        request=request,
        detail={"name": medicine.name, "dosage_form": medicine.dosage_form},
    )
    return MedicineOut.model_validate(medicine)


async def _get_or_404(db, medicine_id: uuid.UUID) -> Medicine:
    medicine = await db.get(Medicine, medicine_id)
    if medicine is None or medicine.deleted_at is not None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Medicine not found")
    return medicine


@router.patch("/{medicine_id}", response_model=MedicineOut)
async def update_medicine(
    medicine_id: uuid.UUID,
    payload: MedicineUpdate,
    db: DbSession,
    actor: DoctorUser,
    request: Request,
) -> MedicineOut:
    medicine = await _get_or_404(db, medicine_id)
    changes = payload.model_dump(exclude_unset=True)
    if "name" in changes and not changes["name"]:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Name cannot be blank")
    if "dosage_form" in changes and changes["dosage_form"] is None:
        changes.pop("dosage_form")
    for key, value in changes.items():
        setattr(medicine, key, value)
    await _flush_or_409(db)
    await audit.record(
        db,
        action=AuditAction.update,
        entity_type="medicine",
        entity_id=medicine.id,
        actor=actor,
        request=request,
        detail={"fields": sorted(changes)},
    )
    return MedicineOut.model_validate(medicine)


@router.delete("/{medicine_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_medicine(
    medicine_id: uuid.UUID, db: DbSession, actor: DoctorUser, request: Request
) -> None:
    """Soft delete: it stops being suggested. Written prescriptions are untouched."""
    medicine = await _get_or_404(db, medicine_id)
    medicine.deleted_at = datetime.now(UTC)
    await db.flush()
    await audit.record(
        db,
        action=AuditAction.soft_delete,
        entity_type="medicine",
        entity_id=medicine.id,
        actor=actor,
        request=request,
        detail={"name": medicine.name},
    )

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request, status
from pydantic import BaseModel, ValidationError
from sqlalchemy import func, or_, select, text
from sqlalchemy.exc import IntegrityError

from app.api.deps import AdminUser, ClinicalUser, DbSession
from app.models import AuditAction, FormInstance, FormInstanceStatus, Patient
from app.schemas.common import Page
from app.schemas.patient import (
    PatientCreate,
    PatientIntakeRequest,
    PatientIntakeResponse,
    PatientOut,
    PatientSummary,
    PatientUpdate,
)
from app.services import audit
from app.services.form_engine import extract_patient_fields, parse_definition, validate_form_data
from app.services.refs import next_casepaper_ref

router = APIRouter(prefix="/patients", tags=["patients"])


async def _next_mrn(db) -> str:
    """`SEVA-YYMM-0001`, restarting each month.

    Two registrations at the same moment used to read the same COUNT(*) and
    collide on one number. Allocation is now serialised per month with a
    transaction-scoped advisory lock (released on commit), and the next number
    is max+1 rather than a count, so a soft-deleted or hand-entered MRN can
    never be handed out twice.
    """
    prefix = f"SEVA-{datetime.now(UTC):%y%m}"
    await db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:key))"), {"key": f"mrn:{prefix}"})
    # The regex guarantees exactly SEVA-YYMM-<digits>, so part 3 is the counter.
    last = await db.scalar(
        text("SELECT max(split_part(mrn, '-', 3)::int) FROM patients WHERE mrn ~ :pattern"),
        {"pattern": f"^{prefix}-[0-9]+$"},
    )
    return f"{prefix}-{(last or 0) + 1:04d}"


async def _flush_new_patient(db, mrn: str) -> None:
    """Flush a new patient, turning a lost race on a hand-entered MRN into a 409."""
    try:
        await db.flush()
    except IntegrityError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, f"MRN {mrn} is already in use") from exc


def validate_patient_fields[M: BaseModel](
    model: type[M], changes: dict[str, Any], column_to_field: dict[str, str]
) -> M:
    """Validate demographics pulled off a form against the patient model.

    A form field may be looser than the patient column it writes (the OPD
    Aadhaar box accepts 1-4 characters, the column needs exactly 4). That used
    to escape as a 500; it is now a normal 422 pinned to the form field, so the
    renderer shows it next to the box the user typed in.
    """
    try:
        return model.model_validate(changes)
    except ValidationError as exc:
        issues = []
        for error in exc.errors():
            column = str(error["loc"][0]) if error["loc"] else ""
            issues.append(
                {
                    "field": column_to_field.get(column, column),
                    "message": error["msg"],
                    "row": None,
                    "column": None,
                }
            )
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"detail": "Form data failed validation", "issues": issues},
        ) from exc


def column_to_field_map(definition) -> dict[str, str]:
    """`{patient column: form field name}` - the reverse of `patient_field_map`."""
    return {column: field for field, column in definition.patient_field_map().items()}


@router.get("", response_model=Page[PatientSummary])
async def list_patients(
    db: DbSession,
    _: ClinicalUser,
    q: str | None = Query(default=None, description="Match name, MRN or phone"),
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> Page[PatientSummary]:
    stmt = select(Patient).where(Patient.deleted_at.is_(None))
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Patient.full_name.ilike(pattern),
                Patient.mrn.ilike(pattern),
                Patient.phone.ilike(pattern),
            )
        )

    total = await db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = await db.scalars(stmt.order_by(Patient.created_at.desc()).limit(limit).offset(offset))
    return Page(
        items=[PatientSummary.model_validate(r) for r in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=PatientOut, status_code=status.HTTP_201_CREATED)
async def create_patient(
    payload: PatientCreate, db: DbSession, actor: ClinicalUser, request: Request
) -> PatientOut:
    mrn = payload.mrn or await _next_mrn(db)
    if await db.scalar(select(Patient.id).where(Patient.mrn == mrn)):
        raise HTTPException(status.HTTP_409_CONFLICT, f"MRN {mrn} is already in use")

    patient = Patient(**payload.model_dump(exclude={"mrn"}), mrn=mrn, created_by_id=actor.id)
    db.add(patient)
    await _flush_new_patient(db, mrn)
    await audit.record(
        db,
        action=AuditAction.create,
        entity_type="patient",
        entity_id=patient.id,
        patient_id=patient.id,
        actor=actor,
        request=request,
        detail={"mrn": mrn},
    )
    return PatientOut.model_validate(patient)


@router.post("/intake", response_model=PatientIntakeResponse, status_code=status.HTTP_201_CREATED)
async def patient_intake(
    payload: PatientIntakeRequest, db: DbSession, actor: ClinicalUser, request: Request
) -> PatientIntakeResponse:
    """Create the patient and their first case paper in one transaction.

    Filling the paper form IS the registration - the sheet has the name, address
    and mobile printed on it - so the UI should never make staff type the
    demographics twice.
    """
    # Imported here: form_schemas imports nothing from this module, but keeping
    # the dependency local documents that patients do not own form logic.
    from app.api.v1.routes.form_schemas import resolve_schema

    schema = await resolve_schema(db, payload.form_key, payload.form_version)
    definition = parse_definition(schema.definition)

    # Intake is always a draft - the point is to save early and finish later.
    cleaned, issues = validate_form_data(definition, payload.data, partial=True)
    if issues:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "detail": "Form data failed validation",
                "issues": [i.model_dump() for i in issues],
            },
        )

    demographics = extract_patient_fields(definition, cleaned)
    if not str(demographics.get("full_name") or "").strip():
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "detail": "Form data failed validation",
                "issues": [
                    {
                        "field": _name_field_for(definition),
                        "message": "Patient name is required to open a case paper",
                    }
                ],
            },
        )

    # Round-trip through PatientCreate so the same rules apply as a direct POST.
    patient_in = validate_patient_fields(
        PatientCreate, demographics, column_to_field_map(definition)
    )
    mrn = patient_in.mrn or await _next_mrn(db)
    if await db.scalar(select(Patient.id).where(Patient.mrn == mrn)):
        raise HTTPException(status.HTTP_409_CONFLICT, f"MRN {mrn} is already in use")

    patient = Patient(**patient_in.model_dump(exclude={"mrn"}), mrn=mrn, created_by_id=actor.id)
    db.add(patient)
    await _flush_new_patient(db, mrn)

    instance = FormInstance(
        ref=await next_casepaper_ref(db),
        patient_id=patient.id,
        form_schema_id=schema.id,
        form_key=schema.key,
        form_version=schema.version,
        data=cleaned,
        status=FormInstanceStatus.draft,
        created_by_id=actor.id,
        updated_by_id=actor.id,
    )
    db.add(instance)
    await db.flush()

    await audit.record(
        db,
        action=AuditAction.create,
        entity_type="patient",
        entity_id=patient.id,
        patient_id=patient.id,
        actor=actor,
        request=request,
        detail={"mrn": mrn, "via": "intake", "form_key": schema.key},
    )
    await audit.record(
        db,
        action=AuditAction.create,
        entity_type="form_instance",
        entity_id=instance.id,
        patient_id=patient.id,
        actor=actor,
        request=request,
        detail={"form_key": schema.key, "status": "draft"},
    )

    return PatientIntakeResponse(
        patient=PatientOut.model_validate(patient),
        form_instance_id=instance.id,
        form_version=schema.version,
    )


def _name_field_for(definition) -> str:
    for field_name, column in definition.patient_field_map().items():
        if column == "full_name":
            return field_name
    return "full_name"


async def get_patient_or_404(db, patient_id: uuid.UUID) -> Patient:
    patient = await db.get(Patient, patient_id)
    if patient is None or patient.deleted_at is not None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Patient not found")
    return patient


@router.get("/{patient_id}", response_model=PatientOut)
async def get_patient(patient_id: uuid.UUID, db: DbSession, _: ClinicalUser) -> PatientOut:
    return PatientOut.model_validate(await get_patient_or_404(db, patient_id))


@router.patch("/{patient_id}", response_model=PatientOut)
async def update_patient(
    patient_id: uuid.UUID,
    payload: PatientUpdate,
    db: DbSession,
    actor: ClinicalUser,
    request: Request,
) -> PatientOut:
    patient = await get_patient_or_404(db, patient_id)
    changes = payload.model_dump(exclude_unset=True)
    for key, value in changes.items():
        setattr(patient, key, value)
    await db.flush()
    await audit.record(
        db,
        action=AuditAction.update,
        entity_type="patient",
        entity_id=patient.id,
        patient_id=patient.id,
        actor=actor,
        request=request,
        detail={"fields": sorted(changes)},
    )
    return PatientOut.model_validate(patient)


@router.delete("/{patient_id}", status_code=status.HTTP_204_NO_CONTENT)
async def soft_delete_patient(
    patient_id: uuid.UUID, db: DbSession, actor: AdminUser, request: Request
) -> None:
    """Soft delete only - forms and media keep pointing at the row."""
    patient = await get_patient_or_404(db, patient_id)
    patient.deleted_at = datetime.now(UTC)
    await db.flush()
    await audit.record(
        db,
        action=AuditAction.soft_delete,
        entity_type="patient",
        entity_id=patient.id,
        patient_id=patient.id,
        actor=actor,
        request=request,
    )


@router.post("/{patient_id}/restore", response_model=PatientOut)
async def restore_patient(
    patient_id: uuid.UUID, db: DbSession, actor: AdminUser, request: Request
) -> PatientOut:
    patient = await db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Patient not found")
    patient.deleted_at = None
    await db.flush()
    await audit.record(
        db,
        action=AuditAction.restore,
        entity_type="patient",
        entity_id=patient.id,
        patient_id=patient.id,
        actor=actor,
        request=request,
    )
    return PatientOut.model_validate(patient)

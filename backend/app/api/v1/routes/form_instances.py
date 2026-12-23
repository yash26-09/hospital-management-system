from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request, Response, status
from sqlalchemy import func, select

from app.api.deps import ClinicalUser, DbSession, DoctorUser
from app.api.v1.routes.form_schemas import resolve_schema
from app.api.v1.routes.patients import (
    column_to_field_map,
    get_patient_or_404,
    validate_patient_fields,
)
from app.models import AuditAction, FormInstance, FormInstanceStatus, FormSchema
from app.schemas.common import Page
from app.schemas.form import (
    FormInstanceCreate,
    FormInstanceOut,
    FormInstanceSummary,
    FormInstanceUpdate,
    FormInstanceWithSchema,
)
from app.schemas.patient import PatientUpdate
from app.services import audit, pdf
from app.services.form_engine import (
    extract_patient_fields,
    parse_definition,
    validate_form_data,
)
from app.services.refs import next_casepaper_ref

router = APIRouter(prefix="/form-instances", tags=["form-instances"])


def _validate_or_422(schema: FormSchema, data: dict, *, partial: bool) -> dict:
    definition = parse_definition(schema.definition)
    cleaned, issues = validate_form_data(definition, data, partial=partial)
    if issues:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "detail": "Form data failed validation",
                "issues": [i.model_dump() for i in issues],
            },
        )
    return cleaned


@router.get("", response_model=Page[FormInstanceSummary])
async def list_form_instances(
    db: DbSession,
    _: ClinicalUser,
    patient_id: uuid.UUID | None = None,
    form_key: str | None = None,
    status_filter: FormInstanceStatus | None = Query(default=None, alias="status"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> Page[FormInstanceSummary]:
    """The patient timeline. Returns metadata only - `data` is fetched per form."""
    stmt = select(FormInstance).where(FormInstance.deleted_at.is_(None))
    if patient_id:
        stmt = stmt.where(FormInstance.patient_id == patient_id)
    if form_key:
        stmt = stmt.where(FormInstance.form_key == form_key)
    if status_filter:
        stmt = stmt.where(FormInstance.status == status_filter)

    total = await db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = await db.scalars(
        stmt.order_by(FormInstance.created_at.desc()).limit(limit).offset(offset)
    )
    return Page(
        items=[FormInstanceSummary.model_validate(r) for r in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=FormInstanceWithSchema, status_code=status.HTTP_201_CREATED)
async def create_form_instance(
    payload: FormInstanceCreate, db: DbSession, actor: ClinicalUser, request: Request
) -> FormInstanceWithSchema:
    if payload.status is FormInstanceStatus.amended:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Amendments are not supported yet; submit the form instead"
        )
    await get_patient_or_404(db, payload.patient_id)
    schema = await resolve_schema(db, payload.form_key, payload.form_version)

    cleaned = _validate_or_422(
        schema, payload.data, partial=payload.status is FormInstanceStatus.draft
    )

    instance = FormInstance(
        ref=await next_casepaper_ref(db),
        patient_id=payload.patient_id,
        form_schema_id=schema.id,
        form_key=schema.key,
        form_version=schema.version,
        data=cleaned,
        status=payload.status,
        created_by_id=actor.id,
        updated_by_id=actor.id,
    )
    db.add(instance)
    await db.flush()
    await audit.record(
        db,
        action=AuditAction.create,
        entity_type="form_instance",
        entity_id=instance.id,
        patient_id=instance.patient_id,
        actor=actor,
        request=request,
        detail={"form_key": schema.key, "status": payload.status.value},
    )
    return _with_schema(instance, schema)


def _with_schema(instance: FormInstance, schema: FormSchema) -> FormInstanceWithSchema:
    return FormInstanceWithSchema(
        **FormInstanceOut.model_validate(instance).model_dump(),
        schema_definition=schema.definition,
        schema_title=schema.title,
        unlocks_media=schema.unlocks_media,
    )


async def _sync_patient_fields(db, instance: FormInstance, actor, request) -> None:
    """Push `maps_to` answers onto the patient record.

    The case paper prints the patient's name and mobile in its own header, so
    correcting them on the form has to correct the record - otherwise the two
    drift apart and the header stops matching the patient it belongs to. MRN is
    excluded: renumbering a registered patient is not a form edit.
    """
    definition = parse_definition(instance.schema.definition)
    changes = extract_patient_fields(definition, instance.data)
    changes.pop("mrn", None)
    if not changes:
        return

    validated = validate_patient_fields(PatientUpdate, changes, column_to_field_map(definition))
    patient = await get_patient_or_404(db, instance.patient_id)
    applied = {
        column: value
        for column, value in validated.model_dump(exclude_unset=True).items()
        if getattr(patient, column) != value
    }
    if not applied:
        return

    for column, value in applied.items():
        setattr(patient, column, value)
    await db.flush()
    await audit.record(
        db,
        action=AuditAction.update,
        entity_type="patient",
        entity_id=patient.id,
        patient_id=patient.id,
        actor=actor,
        request=request,
        detail={"fields": sorted(applied), "via": "form", "form_key": instance.form_key},
    )


async def _get_instance_or_404(db, instance_id: uuid.UUID) -> FormInstance:
    instance = await db.get(FormInstance, instance_id)
    if instance is None or instance.deleted_at is not None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Form not found")
    return instance


@router.get("/{instance_id}", response_model=FormInstanceWithSchema)
async def get_form_instance(
    instance_id: uuid.UUID, db: DbSession, actor: ClinicalUser, request: Request
) -> FormInstanceWithSchema:
    """Instance + its exact schema version in one round trip, so the renderer
    can mount immediately without a second fetch."""
    instance = await _get_instance_or_404(db, instance_id)
    await audit.record(
        db,
        action=AuditAction.view,
        entity_type="form_instance",
        entity_id=instance.id,
        patient_id=instance.patient_id,
        actor=actor,
        request=request,
    )
    return _with_schema(instance, instance.schema)


@router.patch("/{instance_id}", response_model=FormInstanceWithSchema)
async def update_form_instance(
    instance_id: uuid.UUID,
    payload: FormInstanceUpdate,
    db: DbSession,
    actor: ClinicalUser,
    request: Request,
) -> FormInstanceWithSchema:
    instance = await _get_instance_or_404(db, instance_id)
    schema = instance.schema

    # A submitted form is the signed record. The UI shows it read-only, but that
    # is not a control - the API itself must refuse to change it, or anyone with
    # a token can rewrite a signed case paper after the fact.
    if instance.status is not FormInstanceStatus.draft:
        if payload.status is FormInstanceStatus.draft:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                "A submitted form cannot go back to draft",
            )
        if payload.data is not None or (
            payload.status is not None and payload.status is not instance.status
        ):
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                f"This form is {instance.status.value} and can no longer be edited",
            )
        # Re-sending the current status is a harmless no-op (e.g. a double click).
        return _with_schema(instance, schema)

    if payload.status is FormInstanceStatus.amended:
        # There is no amendment workflow yet; letting a draft jump to "amended"
        # would only create a status nobody can explain.
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Amendments are not supported yet; submit the form instead"
        )

    new_status = payload.status or instance.status
    if payload.data is not None:
        # Drafts validate leniently; submitting enforces `required`.
        instance.data = _validate_or_422(
            schema, payload.data, partial=new_status is FormInstanceStatus.draft
        )
    elif payload.status is FormInstanceStatus.submitted:
        instance.data = _validate_or_422(schema, instance.data, partial=False)

    if payload.status is not None:
        instance.status = payload.status

    if payload.data is not None:
        await _sync_patient_fields(db, instance, actor, request)

    instance.updated_by_id = actor.id
    await db.flush()
    await audit.record(
        db,
        action=AuditAction.update,
        entity_type="form_instance",
        entity_id=instance.id,
        patient_id=instance.patient_id,
        actor=actor,
        request=request,
        detail={"status": instance.status.value},
    )
    return _with_schema(instance, schema)


@router.get("/{instance_id}/pdf")
async def export_pdf(
    instance_id: uuid.UUID,
    db: DbSession,
    actor: ClinicalUser,
    request: Request,
    lang: Literal["en", "mr", "hi"] = "en",
) -> Response:
    """Printable case paper. Small documents, so streaming straight back is fine -
    unlike patient media, which never passes through this server."""
    instance = await _get_instance_or_404(db, instance_id)
    patient = await get_patient_or_404(db, instance.patient_id)

    try:
        payload = await pdf.render_form_instance(instance, instance.schema, patient, lang)
    except pdf.PdfEngineUnavailable as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc
    await audit.record(
        db,
        action=AuditAction.export_pdf,
        entity_type="form_instance",
        entity_id=instance.id,
        patient_id=instance.patient_id,
        actor=actor,
        request=request,
    )
    filename = f"{patient.mrn}-{instance.form_key}-{instance.created_at:%Y%m%d}.pdf"
    return Response(
        content=payload,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )


@router.delete("/{instance_id}", status_code=status.HTTP_204_NO_CONTENT)
async def soft_delete_form_instance(
    instance_id: uuid.UUID, db: DbSession, actor: DoctorUser, request: Request
) -> None:
    instance = await _get_instance_or_404(db, instance_id)
    instance.deleted_at = datetime.now(UTC)
    await db.flush()
    await audit.record(
        db,
        action=AuditAction.soft_delete,
        entity_type="form_instance",
        entity_id=instance.id,
        patient_id=instance.patient_id,
        actor=actor,
        request=request,
    )

"""Form schema CRUD.

This is how a new paper form gets digitised: POST a JSON definition. There is
no per-form table, no per-form route and no per-form React component.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Query, Request, status
from pydantic import ValidationError
from sqlalchemy import func, select

from app.api.deps import ClinicalUser, DbSession, DoctorUser
from app.models import AuditAction, FormInstance, FormSchema
from app.schemas.form import FormSchemaCreate, FormSchemaOut, FormSchemaSummary, FormSchemaUpdate
from app.services import audit
from app.services.form_engine import parse_definition

router = APIRouter(prefix="/form-schemas", tags=["form-schemas"])


def _parse_or_422(raw: dict):
    try:
        return parse_definition(raw)
    except (ValidationError, ValueError) as exc:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY, f"Invalid form definition: {exc}"
        ) from exc


@router.get("", response_model=list[FormSchemaSummary])
async def list_form_schemas(
    db: DbSession,
    _: ClinicalUser,
    category: str | None = None,
    include_inactive: bool = False,
    all_versions: bool = Query(False, description="Return every version, not just the latest"),
) -> list[FormSchemaSummary]:
    stmt = select(FormSchema).where(FormSchema.deleted_at.is_(None))
    if not include_inactive:
        stmt = stmt.where(FormSchema.is_active.is_(True))
    if category:
        stmt = stmt.where(FormSchema.category == category)

    if not all_versions:
        latest = (
            select(FormSchema.key, func.max(FormSchema.version).label("version"))
            .where(FormSchema.deleted_at.is_(None))
            .group_by(FormSchema.key)
            .subquery()
        )
        stmt = stmt.join(
            latest, (FormSchema.key == latest.c.key) & (FormSchema.version == latest.c.version)
        )

    rows = await db.scalars(stmt.order_by(FormSchema.category, FormSchema.title))
    return [FormSchemaSummary.model_validate(r) for r in rows]


async def resolve_schema(db, key: str, version: int | None = None) -> FormSchema:
    stmt = select(FormSchema).where(FormSchema.key == key, FormSchema.deleted_at.is_(None))
    if version is not None:
        stmt = stmt.where(FormSchema.version == version)
    else:
        stmt = stmt.where(FormSchema.is_active.is_(True))
    schema = await db.scalar(stmt.order_by(FormSchema.version.desc()).limit(1))
    if schema is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No form schema for key {key!r}")
    return schema


@router.get("/{key}", response_model=FormSchemaOut)
async def get_form_schema(
    key: str, db: DbSession, _: ClinicalUser, version: int | None = None
) -> FormSchemaOut:
    return FormSchemaOut.model_validate(await resolve_schema(db, key, version))


@router.post("", response_model=FormSchemaOut, status_code=status.HTTP_201_CREATED)
async def create_form_schema(
    payload: FormSchemaCreate, db: DbSession, actor: DoctorUser, request: Request
) -> FormSchemaOut:
    definition = _parse_or_422(payload.definition)

    existing_max = await db.scalar(
        select(func.max(FormSchema.version)).where(FormSchema.key == definition.key)
    )
    if existing_max is not None and definition.version <= existing_max:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Form {definition.key!r} is already at version {existing_max}; "
            f"bump `version` to {existing_max + 1} to publish a new one",
        )

    schema = FormSchema(
        key=definition.key,
        version=definition.version,
        title=definition.title,
        title_mr=definition.title_mr,
        category=definition.category,
        description=definition.description,
        unlocks_media=definition.unlocks_media,
        definition=payload.definition,
        is_active=payload.is_active,
    )
    db.add(schema)
    await db.flush()

    if payload.is_active:
        # Only one active version per key.
        await _deactivate_other_versions(db, schema)

    await audit.record(
        db,
        action=AuditAction.create,
        entity_type="form_schema",
        entity_id=schema.id,
        actor=actor,
        request=request,
        detail={"key": schema.key, "version": schema.version},
    )
    return FormSchemaOut.model_validate(schema)


async def _deactivate_other_versions(db, schema: FormSchema) -> None:
    others = await db.scalars(
        select(FormSchema).where(
            FormSchema.key == schema.key,
            FormSchema.id != schema.id,
            FormSchema.is_active.is_(True),
        )
    )
    for other in others:
        other.is_active = False
    await db.flush()


@router.patch("/{schema_id}", response_model=FormSchemaOut)
async def update_form_schema(
    schema_id: uuid.UUID,
    payload: FormSchemaUpdate,
    db: DbSession,
    actor: DoctorUser,
    request: Request,
) -> FormSchemaOut:
    """Toggle active, or publish a new version.

    A schema with filled instances is never mutated in place - changing
    `definition` publishes version N+1 so old instances still render.
    """
    schema = await db.get(FormSchema, schema_id)
    if schema is None or schema.deleted_at is not None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Form schema not found")

    if payload.definition is not None:
        definition = _parse_or_422(payload.definition)
        if definition.key != schema.key:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cannot change a schema's key")

        in_use = await db.scalar(
            select(func.count())
            .select_from(FormInstance)
            .where(FormInstance.form_schema_id == schema.id)
        )
        if in_use:
            next_version = (
                await db.scalar(
                    select(func.max(FormSchema.version)).where(FormSchema.key == schema.key)
                )
                or schema.version
            ) + 1
            raw = {**payload.definition, "version": next_version}
            new_schema = FormSchema(
                key=schema.key,
                version=next_version,
                title=definition.title,
                title_mr=definition.title_mr,
                category=definition.category,
                description=definition.description,
                unlocks_media=definition.unlocks_media,
                definition=raw,
                is_active=True,
            )
            db.add(new_schema)
            await db.flush()
            await _deactivate_other_versions(db, new_schema)
            await audit.record(
                db,
                action=AuditAction.create,
                entity_type="form_schema",
                entity_id=new_schema.id,
                actor=actor,
                request=request,
                detail={
                    "key": schema.key,
                    "version": next_version,
                    "reason": "edited while in use",
                },
            )
            return FormSchemaOut.model_validate(new_schema)

        schema.definition = payload.definition
        schema.title = definition.title
        schema.title_mr = definition.title_mr
        schema.category = definition.category
        schema.description = definition.description
        schema.unlocks_media = definition.unlocks_media

    if payload.is_active is not None:
        schema.is_active = payload.is_active
        if payload.is_active:
            await _deactivate_other_versions(db, schema)

    await db.flush()
    await audit.record(
        db,
        action=AuditAction.update,
        entity_type="form_schema",
        entity_id=schema.id,
        actor=actor,
        request=request,
    )
    return FormSchemaOut.model_validate(schema)


@router.delete("/{schema_id}", status_code=status.HTTP_204_NO_CONTENT)
async def soft_delete_form_schema(
    schema_id: uuid.UUID, db: DbSession, actor: DoctorUser, request: Request
) -> None:
    schema = await db.get(FormSchema, schema_id)
    if schema is None or schema.deleted_at is not None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Form schema not found")
    schema.deleted_at = datetime.now(UTC)
    schema.is_active = False
    await db.flush()
    await audit.record(
        db,
        action=AuditAction.soft_delete,
        entity_type="form_schema",
        entity_id=schema.id,
        actor=actor,
        request=request,
    )

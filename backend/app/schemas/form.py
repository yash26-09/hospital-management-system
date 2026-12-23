from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import FormInstanceStatus
from app.services.form_engine import ValidationIssue


class FormSchemaSummary(BaseModel):
    """Listing shape - excludes `definition`, which can be large."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    key: str
    version: int
    title: str
    title_mr: str | None
    category: str
    description: str | None
    is_active: bool
    unlocks_media: bool
    #: Hidden from the form picker; reached only via a branch choice.
    opened_by_choice: bool = False


class FormSchemaOut(FormSchemaSummary):
    definition: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class FormSchemaCreate(BaseModel):
    """Adding one of the doctor's paper forms is this request - no code change."""

    definition: dict[str, Any]
    is_active: bool = True


class FormSchemaUpdate(BaseModel):
    is_active: bool | None = None
    #: Editing a published schema's fields creates a NEW version rather than
    #: mutating the old one, so historical instances still render correctly.
    definition: dict[str, Any] | None = None


class FormInstanceCreate(BaseModel):
    patient_id: uuid.UUID
    form_key: str
    form_version: int | None = None  # defaults to the latest active version
    data: dict[str, Any] = Field(default_factory=dict)
    status: FormInstanceStatus = FormInstanceStatus.draft


class FormInstanceUpdate(BaseModel):
    data: dict[str, Any] | None = None
    status: FormInstanceStatus | None = None


class FormInstanceSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    ref: str
    patient_id: uuid.UUID
    form_key: str
    form_version: int
    status: FormInstanceStatus
    created_at: datetime
    updated_at: datetime
    created_by_id: uuid.UUID


class CasepaperRow(BaseModel):
    """One row of the Casepaper Ledger.

    Everything the table renders comes from a single joined query - the ledger
    must never fan out into a request per row, and it never ships `data`.
    """

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    ref: str
    patient_id: uuid.UUID
    patient_name: str
    patient_mrn: str
    visit_date: date
    doctor_name: str
    case_type: str
    form_key: str
    form_title: str
    status: FormInstanceStatus
    created_at: datetime
    updated_at: datetime


class CasepaperHistoryEntry(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    action: str
    entity_type: str
    actor_name: str | None
    actor_email: str | None
    detail: dict[str, Any]
    created_at: datetime


class FormInstanceOut(FormInstanceSummary):
    form_schema_id: uuid.UUID
    data: dict[str, Any]
    updated_by_id: uuid.UUID | None


class FormInstanceWithSchema(FormInstanceOut):
    """Single round trip for the fill/view screen - instance plus its schema."""

    schema_definition: dict[str, Any]
    schema_title: str
    unlocks_media: bool


class FormValidationError(BaseModel):
    detail: str = "Form data failed validation"
    issues: list[ValidationIssue]

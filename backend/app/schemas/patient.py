from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Annotated, Any

from pydantic import AfterValidator, BaseModel, ConfigDict, Field
from pydantic_core import PydanticCustomError

from app.models.enums import Sex


def _clean_aadhaar(value: str) -> str:
    """Accept it as printed on the card (1234 5678 9012); store the digits."""
    digits = value.replace(" ", "").replace("-", "")
    if len(digits) != 12 or not (digits.isascii() and digits.isdigit()):
        raise PydanticCustomError("aadhaar", "Aadhaar number must be 12 digits")
    return digits


AadhaarNumber = Annotated[str, AfterValidator(_clean_aadhaar)]


class PatientBase(BaseModel):
    full_name: str = Field(min_length=1, max_length=255)
    sex: Sex | None = None
    date_of_birth: date | None = None
    age_years: int | None = Field(default=None, ge=0, le=130)
    phone: str | None = Field(default=None, max_length=32)
    aadhaar_number: AadhaarNumber | None = None
    aadhaar_last4: str | None = Field(default=None, min_length=4, max_length=4)
    address: str | None = None
    guardian_name: str | None = Field(default=None, max_length=255)
    guardian_relation: str | None = Field(default=None, max_length=64)
    guardian_phone: str | None = Field(default=None, max_length=32)
    blood_group: str | None = Field(default=None, max_length=8)
    extra: dict[str, Any] = Field(default_factory=dict)


class PatientCreate(PatientBase):
    #: Optional - generated from a date-based sequence when the clinic has no number yet.
    mrn: str | None = Field(default=None, max_length=32)


class PatientUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=255)
    sex: Sex | None = None
    date_of_birth: date | None = None
    age_years: int | None = Field(default=None, ge=0, le=130)
    phone: str | None = Field(default=None, max_length=32)
    aadhaar_number: AadhaarNumber | None = None
    aadhaar_last4: str | None = Field(default=None, min_length=4, max_length=4)
    address: str | None = None
    guardian_name: str | None = Field(default=None, max_length=255)
    guardian_relation: str | None = Field(default=None, max_length=64)
    guardian_phone: str | None = Field(default=None, max_length=32)
    blood_group: str | None = Field(default=None, max_length=8)
    extra: dict[str, Any] | None = None


class PatientOut(PatientBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    mrn: str
    created_at: datetime
    updated_at: datetime


class PatientIntakeRequest(BaseModel):
    """Register a patient straight from a filled case paper.

    The paper form carries the patient's name, address and mobile in its own
    header, so registration and the first case paper are one act of filling.
    Fields marked `maps_to` in the schema become the patient record.
    """

    form_key: str
    form_version: int | None = None
    data: dict[str, Any] = Field(default_factory=dict)


class PatientIntakeResponse(BaseModel):
    patient: PatientOut
    form_instance_id: uuid.UUID
    form_version: int


class PatientSummary(BaseModel):
    """Row shape for the patient list - deliberately narrow so the list stays fast."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    mrn: str
    full_name: str
    sex: Sex | None
    age_years: int | None
    phone: str | None
    created_at: datetime

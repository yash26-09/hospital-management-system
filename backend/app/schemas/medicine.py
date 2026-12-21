from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator

DosageForm = Literal[
    "Tablet",
    "Capsule",
    "Syrup",
    "Suspension",
    "Injection",
    "IV fluid",
    "Ointment",
    "Cream",
    "Gel",
    "Drops",
    "Sachet",
    "Inhaler",
    "Suppository",
    "Other",
]

#: How the doctor writes the form on a prescription.
FORM_PREFIX: dict[str, str] = {
    "Tablet": "Tab.",
    "Capsule": "Cap.",
    "Syrup": "Syp.",
    "Suspension": "Susp.",
    "Injection": "Inj.",
    "IV fluid": "IV",
    "Ointment": "Oint.",
    "Cream": "Cream",
    "Gel": "Gel",
    "Drops": "Drops",
    "Sachet": "Sachet",
    "Inhaler": "Inh.",
    "Suppository": "Supp.",
    "Other": "",
}


def medicine_label(name: str, dosage_form: str, strength: str | None) -> str:
    """`Tab. Paracetamol 500 mg` - the text a pick puts into the Rx row."""
    parts = [FORM_PREFIX.get(dosage_form, ""), name, strength or ""]
    return " ".join(part for part in parts if part)


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    value = " ".join(value.split())
    return value or None


class MedicineCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    generic_name: str | None = Field(default=None, max_length=255)
    dosage_form: DosageForm = "Tablet"
    strength: str | None = Field(default=None, max_length=64)

    @field_validator("name", "generic_name", "strength", mode="before")
    @classmethod
    def _squash_spaces(cls, value: str | None) -> str | None:
        return _clean(value)


class MedicineUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    generic_name: str | None = Field(default=None, max_length=255)
    dosage_form: DosageForm | None = None
    strength: str | None = Field(default=None, max_length=64)

    @field_validator("name", "generic_name", "strength", mode="before")
    @classmethod
    def _squash_spaces(cls, value: str | None) -> str | None:
        return _clean(value)


class MedicineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    generic_name: str | None
    dosage_form: str
    strength: str | None
    created_at: datetime

    @computed_field  # type: ignore[prop-decorator]
    @property
    def label(self) -> str:
        return medicine_label(self.name, self.dosage_form, self.strength)

"""Schema-driven form engine.

A form is a JSON `definition` stored in `form_schemas.definition`. The frontend
renderer and this validator are the only two things that read it, so adding one
of the paper forms the doctor hands us is an INSERT, not a deploy.

Definition shape::

    {
      "key": "opd_case_paper",
      "title": "OPD Case Paper",
      "version": 1,
      "sections": [
        {"id": "vitals", "title": "Vitals", "columns": 2, "fields": [<field>, ...]}
      ]
    }

Field shape (only ``name``, ``label``, ``type`` are always meaningful)::

    {
      "name": "pulse", "label": "Pulse", "type": "number",
      "required": false, "width": "half", "unit": "bpm",
      "options": [{"value": "yes", "label": "Yes"}],   # select/radio/checklist
      "columns": [<field>, ...],                       # table only
      "grid_rows": [{"name": "cough", "label": "Cough"}],  # yes_no_grid only
      "text": "...",                                   # consent_text / static_text
      "accept": ["image", "video"],                    # media
      "visibleWhen": {"field": "other_name", "equals": "x"}
    }
"""

from __future__ import annotations

import re
from datetime import date, datetime, time
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

FieldType = Literal[
    "text",
    "textarea",
    "number",
    "integer",
    "date",
    "time",
    "datetime",
    "select",
    "radio",
    "checkbox",
    "checklist",
    "yes_no_grid",
    "table",
    "signature",
    "media",
    "consent_text",
    "static_text",
    "diagram",
    "divider",
]

#: Types that render but never hold an answer of their own.
PRESENTATIONAL_TYPES: frozenset[str] = frozenset(
    {"static_text", "divider", "consent_text", "diagram"}
)

#: Patient columns a form field may write through `maps_to`. Deliberately an
#: allowlist: a schema is data, and data must not be able to name any column it
#: likes. Clinical measurements are absent on purpose - they belong to the visit,
#: not to the patient.
PATIENT_WRITABLE_FIELDS: frozenset[str] = frozenset(
    {
        "mrn",
        "full_name",
        "sex",
        "date_of_birth",
        "age_years",
        "phone",
        "aadhaar_number",
        # Written by OPD case papers up to v2, which stay readable and editable.
        "aadhaar_last4",
        "address",
        "guardian_name",
        "guardian_relation",
        "guardian_phone",
        "blood_group",
    }
)

FIELD_NAME_RE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
#: A bare file name - a schema must not be able to point the browser elsewhere.
DIAGRAM_IMAGE_RE = re.compile(r"[a-z0-9][a-z0-9-]*\.(png|jpg|svg|webp)")


class FieldOption(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: str
    label: str
    label_mr: str | None = None
    label_hi: str | None = None


class VisibleWhen(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    field: str
    equals: Any = None
    in_: list[Any] | None = Field(default=None, alias="in")
    truthy: bool | None = None


class GridRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    label: str
    label_mr: str | None = None
    label_hi: str | None = None


class FormField(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    name: str
    label: str
    label_mr: str | None = None
    label_hi: str | None = None
    type: FieldType = "text"
    required: bool = False
    placeholder: str | None = None
    help: str | None = None
    unit: str | None = None
    default: Any = None
    width: Literal["full", "half", "third", "quarter"] = "full"

    # numeric / text constraints
    min: float | None = None
    max: float | None = None
    max_length: int | None = None
    rows: int | None = None  # textarea height in lines

    options: list[FieldOption] | None = None
    columns: list[FormField] | None = None  # table
    grid_rows: list[GridRow] | None = None  # yes_no_grid
    min_rows: int = 1  # table: blank rows the renderer starts with
    max_rows: int | None = None

    text: str | None = None  # consent_text / static_text body
    text_mr: str | None = None
    text_hi: str | None = None

    #: diagram: a file in frontend/public/diagrams/, shown as a reference picture.
    image: str | None = None

    accept: list[Literal["image", "video", "document", "audio"]] | None = None
    multiple: bool = True

    #: Also write this answer onto the patient record. The paper forms print the
    #: patient's name/address/mobile in the form header, so registration and the
    #: first case paper are one act of filling; this keeps them one form without
    #: teaching the engine anything about patients beyond a column name.
    maps_to: str | None = None

    #: Suggest entries from a clinic-maintained list as the user types (text
    #: fields and table columns only). The answer stays free text: a pick just
    #: fills the box, so a prescription keeps exactly what was written even if
    #: the list entry later changes. Only the medicine list exists today.
    suggest: Literal["medicines"] | None = None

    visible_when: VisibleWhen | None = Field(default=None, alias="visibleWhen")

    @field_validator("name")
    @classmethod
    def _valid_name(cls, v: str) -> str:
        if not FIELD_NAME_RE.match(v):
            raise ValueError(
                f"field name {v!r} must be snake_case, start with a letter, max 64 chars"
            )
        return v


FormField.model_rebuild()


class FormSection(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    id: str
    title: str | None = None
    title_mr: str | None = None
    title_hi: str | None = None
    description: str | None = None
    columns: Literal[1, 2, 3, 4] = 1
    #: Which printed sheet this section belongs to. A definition whose sections
    #: all sit on page 1 renders exactly as before; more than one page turns the
    #: renderer into a wizard and puts a page break in the PDF.
    page: int = 1
    fields: list[FormField] = Field(default_factory=list)
    visible_when: VisibleWhen | None = Field(default=None, alias="visibleWhen")


class NextForm(BaseModel):
    """One branch offered after a form is submitted.

    The label is the clinical decision being made ("Patient is going for
    surgery"), not the name of the form it opens - staff pick by what is
    happening to the patient, not by paperwork.
    """

    model_config = ConfigDict(extra="forbid")

    key: str
    label: str
    label_mr: str | None = None
    label_hi: str | None = None
    description: str | None = None


class FormDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    key: str
    title: str
    title_mr: str | None = None
    title_hi: str | None = None
    version: int = 1
    category: str = "general"
    description: str | None = None
    unlocks_media: bool = False
    #: True for forms that are not part of every patient's paperwork: they are
    #: hidden from the "pick a form" list and reached only by choosing the
    #: branch that opens them, so nobody fills a surgical consent by accident.
    opened_by_choice: bool = False
    #: Shorthand for a single unconditional follow-on. Normalised into
    #: `next_forms` by `parse_definition`, so nothing downstream reads it.
    next_form_key: str | None = None
    #: What can follow this form, offered as a choice on submit.
    #:
    #: A choice rather than an automatic jump, because the branch depends on a
    #: clinical decision the software cannot make: most OPD patients go home,
    #: some are admitted, some are going for surgery. Nothing opens until
    #: somebody picks. Kept in the schema so the clinic's paper workflow is
    #: described by data, not by hardcoded navigation.
    next_forms: list[NextForm] = Field(default_factory=list)
    sections: list[FormSection] = Field(default_factory=list)

    def iter_fields(self):
        for section in self.sections:
            for field in section.fields:
                yield section, field

    def field_map(self) -> dict[str, FormField]:
        return {f.name: f for _, f in self.iter_fields()}

    def section_of(self, field_name: str) -> FormSection | None:
        for section, field in self.iter_fields():
            if field.name == field_name:
                return section
        return None

    def media_fields(self) -> list[FormField]:
        return [f for _, f in self.iter_fields() if f.type == "media"]

    @property
    def pages(self) -> list[int]:
        return sorted({s.page for s in self.sections}) or [1]

    def sections_for_page(self, page: int) -> list[FormSection]:
        return [s for s in self.sections if s.page == page]

    def patient_field_map(self) -> dict[str, str]:
        """`{form field name: patient column}` for every field carrying `maps_to`."""
        return {f.name: f.maps_to for _, f in self.iter_fields() if f.maps_to}


def parse_definition(raw: dict[str, Any]) -> FormDefinition:
    """Validate a schema definition. Raises ValidationError / ValueError on bad input."""
    definition = FormDefinition.model_validate(raw)

    # `next_form_key` is shorthand for one unlabelled branch; fold it in so
    # every consumer only ever reads `next_forms`.
    if definition.next_form_key and not definition.next_forms:
        definition.next_forms = [
            NextForm(key=definition.next_form_key, label="Continue to the next form")
        ]
    if len({branch.key for branch in definition.next_forms}) != len(definition.next_forms):
        raise ValueError(f"form {definition.key!r} offers the same next form twice")
    if any(branch.key == definition.key for branch in definition.next_forms):
        raise ValueError(f"form {definition.key!r} cannot follow itself")

    seen: set[str] = set()
    for _, field in definition.iter_fields():
        if field.name in seen:
            raise ValueError(f"duplicate field name {field.name!r} in form {definition.key!r}")
        seen.add(field.name)
        if field.type in {"select", "radio", "checklist"} and not field.options:
            raise ValueError(f"field {field.name!r} of type {field.type} needs options")
        if field.type == "table" and not field.columns:
            raise ValueError(f"table field {field.name!r} needs columns")
        if field.type == "diagram" and not DIAGRAM_IMAGE_RE.fullmatch(field.image or ""):
            raise ValueError(f"diagram field {field.name!r} needs an image file name")
        if field.type == "yes_no_grid" and not field.grid_rows:
            raise ValueError(f"yes_no_grid field {field.name!r} needs grid_rows")
        for candidate in [field, *(field.columns or [])]:
            if candidate.suggest and candidate.type != "text":
                raise ValueError(
                    f"field {candidate.name!r} has suggest={candidate.suggest!r}, which only "
                    f"works on text fields, not {candidate.type}"
                )
        if field.maps_to and field.maps_to not in PATIENT_WRITABLE_FIELDS:
            raise ValueError(
                f"field {field.name!r} maps_to {field.maps_to!r}, which is not a writable "
                f"patient column; allowed: {sorted(PATIENT_WRITABLE_FIELDS)}"
            )
    for section in definition.sections:
        if section.page < 1:
            raise ValueError(f"section {section.id!r} has page {section.page}; pages start at 1")
    return definition


def _signed(value: Any) -> bool:
    return isinstance(value, dict) and bool(str(value.get("name") or "").strip())


def consent_signed(definition: FormDefinition, data: dict[str, Any]) -> bool:
    """Has this consent been signed, judged from SAVED answers?

    Every required signature must carry a signatory name; a form whose
    signatures are all optional needs at least one. A form with no signature
    field cannot be "unsigned". The frontend mirrors this exactly
    (`isConsentSigned` in form-schema.ts) so the upload button unlocks on the
    same condition the API enforces.
    """
    signatures = [f for _, f in definition.iter_fields() if f.type == "signature"]
    if not signatures:
        return True
    required = [f for f in signatures if f.required]
    if required:
        return all(_signed(data.get(f.name)) for f in required)
    return any(_signed(data.get(f.name)) for f in signatures)


def extract_patient_fields(definition: FormDefinition, data: dict[str, Any]) -> dict[str, Any]:
    """Pull the answers that belong on the patient record out of filled form data.

    Blank answers are skipped rather than written as empty strings, so saving a
    half-filled draft never wipes demographics captured earlier.
    """
    out: dict[str, Any] = {}
    for field_name, column in definition.patient_field_map().items():
        value = data.get(field_name)
        if _is_blank(value):
            continue
        out[column] = value
    return out


# ---------------------------------------------------------------------------
# Answer validation
# ---------------------------------------------------------------------------


#: `ValidationIssue.field` for a problem with the form as a whole rather than
#: one field. The frontend shows its message instead of pinning it to an input.
FORM_LEVEL_ISSUE = "__form__"


class ValidationIssue(BaseModel):
    field: str
    message: str
    row: int | None = None
    column: str | None = None


def _is_blank(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip()) or value == []


def _has_answer(field: FormField, value: Any) -> bool:
    """Did the user actually record something here?

    Stricter than `not _is_blank`: the renderer pre-fills structural defaults (an
    unticked checkbox, a signature object with empty strings, blank table rows,
    an empty grid) that look like values but carry no information.
    """
    if _is_blank(value):
        return False
    if field.type == "checkbox":
        return value is True
    if field.type == "signature":
        return isinstance(value, dict) and bool(str(value.get("name") or "").strip())
    if field.type == "table":
        return isinstance(value, list) and any(
            isinstance(row, dict) and not all(_is_blank(v) for v in row.values()) for row in value
        )
    if field.type == "yes_no_grid":
        return isinstance(value, dict) and any(not _is_blank(v) for v in value.values())
    return True


def _coerce_scalar(
    field: FormField,
    value: Any,
    issues: list[ValidationIssue],
    *,
    row: int | None = None,
    column: str | None = None,
) -> Any:
    """Coerce and range-check one scalar answer, returning the normalised value."""
    fname = field.name

    def fail(msg: str) -> None:
        issues.append(ValidationIssue(field=fname, message=msg, row=row, column=column))

    if field.type in {"number", "integer"}:
        try:
            num: float | int = float(value) if field.type == "number" else int(value)
        except (TypeError, ValueError):
            fail(f"{field.label} must be a number")
            return None
        if field.min is not None and num < field.min:
            fail(f"{field.label} must be at least {field.min}")
        if field.max is not None and num > field.max:
            fail(f"{field.label} must be at most {field.max}")
        return num

    if field.type in {"date", "time", "datetime"}:
        parser = {
            "date": date.fromisoformat,
            "time": time.fromisoformat,
            "datetime": datetime.fromisoformat,
        }[field.type]
        try:
            parser(str(value))
        except ValueError:
            fail(f"{field.label} must be a valid {field.type} in ISO format")
        return str(value)

    if field.type == "checkbox":
        return bool(value)

    if field.type in {"select", "radio"}:
        allowed = {o.value for o in field.options or []}
        if str(value) not in allowed:
            fail(f"{field.label}: {value!r} is not one of {sorted(allowed)}")
        return str(value)

    if field.type == "checklist":
        if not isinstance(value, list):
            fail(f"{field.label} must be a list of selected values")
            return []
        allowed = {o.value for o in field.options or []}
        unknown = [v for v in value if str(v) not in allowed]
        if unknown:
            fail(f"{field.label}: unknown option(s) {unknown}")
        return [str(v) for v in value]

    if field.type == "signature":
        if not isinstance(value, dict):
            fail(f"{field.label} must be a signature object")
            return None
        extra_keys = set(value) - {"name", "date", "relation", "image_key", "drawn"}
        if extra_keys:
            fail(f"{field.label}: unexpected signature keys {sorted(extra_keys)}")
        if field.required and not str(value.get("name") or "").strip():
            fail(f"{field.label}: signatory name is required")
        return value

    if field.type == "media":
        if not isinstance(value, list):
            fail(f"{field.label} must be a list of media asset ids")
            return []
        return [str(v) for v in value]

    text_value = str(value)
    if field.max_length and len(text_value) > field.max_length:
        fail(f"{field.label} must be at most {field.max_length} characters")
    return text_value


def _visible(cond: VisibleWhen | None, data: dict[str, Any]) -> bool:
    if cond is None:
        return True
    other = data.get(cond.field)
    if cond.truthy is not None:
        return bool(other) is cond.truthy
    if cond.in_ is not None:
        return other in cond.in_
    return other == cond.equals


def validate_form_data(
    definition: FormDefinition,
    data: dict[str, Any],
    *,
    partial: bool = False,
) -> tuple[dict[str, Any], list[ValidationIssue]]:
    """Validate answers against a schema.

    ``partial=True`` (draft save) skips required checks but still type-checks and
    reports unknown keys. Returns ``(cleaned_data, issues)``.
    """
    issues: list[ValidationIssue] = []
    cleaned: dict[str, Any] = {}
    fields = definition.field_map()

    for key in sorted(set(data) - set(fields)):
        issues.append(ValidationIssue(field=key, message="unknown field - not in this form schema"))

    for name, field in fields.items():
        if field.type in PRESENTATIONAL_TYPES:
            continue

        section = definition.section_of(name)
        visible = _visible(section.visible_when if section else None, data) and _visible(
            field.visible_when, data
        )
        raw = data.get(name)

        if _is_blank(raw):
            if field.required and visible and not partial:
                issues.append(ValidationIssue(field=name, message=f"{field.label} is required"))
            if raw is not None:
                cleaned[name] = raw
            continue

        if not visible:
            # Keep the value - the user may flip the condition back - but do not enforce it.
            cleaned[name] = raw
            continue

        if field.type == "table":
            cleaned[name] = _validate_table(field, raw, issues, partial=partial)
        elif field.type == "yes_no_grid":
            cleaned[name] = _validate_yes_no_grid(field, raw, issues)
        else:
            cleaned[name] = _coerce_scalar(field, raw, issues)

    # A form with no required fields (the IPD folder has none) could otherwise
    # be submitted completely blank, locking an empty record as "signed".
    # Only checked when nothing else is wrong, so it never adds noise on top of
    # real field errors.
    if not partial and not issues:
        answered = any(
            _has_answer(field, data.get(name))
            for name, field in fields.items()
            if field.type not in PRESENTATIONAL_TYPES
        )
        if not answered:
            issues.append(
                ValidationIssue(
                    field=FORM_LEVEL_ISSUE,
                    message="This form is empty - fill in at least one field before submitting",
                )
            )

    return cleaned, issues


def _validate_table(
    field: FormField, raw: Any, issues: list[ValidationIssue], *, partial: bool
) -> list[dict[str, Any]]:
    if not isinstance(raw, list):
        issues.append(
            ValidationIssue(field=field.name, message=f"{field.label} must be a list of rows")
        )
        return []
    if field.max_rows is not None and len(raw) > field.max_rows:
        issues.append(
            ValidationIssue(
                field=field.name, message=f"{field.label} allows at most {field.max_rows} rows"
            )
        )

    columns = {c.name: c for c in field.columns or []}
    out: list[dict[str, Any]] = []
    for index, row in enumerate(raw):
        if not isinstance(row, dict):
            issues.append(
                ValidationIssue(field=field.name, message="row must be an object", row=index)
            )
            continue
        if all(_is_blank(v) for v in row.values()):
            continue  # drop the blank trailing rows the renderer keeps around
        clean_row: dict[str, Any] = {}
        for col_name, col in columns.items():
            value = row.get(col_name)
            if _is_blank(value):
                if col.required and not partial:
                    issues.append(
                        ValidationIssue(
                            field=field.name,
                            message=f"{col.label} is required",
                            row=index,
                            column=col_name,
                        )
                    )
                continue
            clean_row[col_name] = _coerce_scalar(col, value, issues, row=index, column=col_name)
        for extra in sorted(set(row) - set(columns)):
            issues.append(
                ValidationIssue(field=field.name, message=f"unknown column {extra!r}", row=index)
            )
        out.append(clean_row)
    return out


def _validate_yes_no_grid(
    field: FormField, raw: Any, issues: list[ValidationIssue]
) -> dict[str, Any]:
    if not isinstance(raw, dict):
        issues.append(ValidationIssue(field=field.name, message=f"{field.label} must be an object"))
        return {}
    allowed_rows = {r.name for r in field.grid_rows or []}
    allowed_values = {o.value for o in field.options or []} or {"yes", "no", "na"}
    out: dict[str, Any] = {}
    for row_name, value in raw.items():
        if row_name not in allowed_rows:
            issues.append(ValidationIssue(field=field.name, message=f"unknown row {row_name!r}"))
            continue
        if _is_blank(value):
            continue
        if str(value) not in allowed_values:
            issues.append(
                ValidationIssue(
                    field=field.name,
                    message=f"{row_name}: {value!r} not in {sorted(allowed_values)}",
                )
            )
            continue
        out[row_name] = str(value)
    return out

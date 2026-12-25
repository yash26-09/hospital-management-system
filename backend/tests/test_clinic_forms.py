"""The digitised clinic forms from "Seva hospital Forms.pdf"."""

from typing import Any

import pytest

from app.seeds.consents import BT_CONSENT, BT_CONSENT_TEXT, SURGERY_CONSENT
from app.seeds.form_schemas import ALL_SEED_SCHEMAS, CLINIC_FORMS
from app.seeds.ipd_case_paper import IPD_CASE_PAPER
from app.services.form_engine import (
    FORM_LEVEL_ISSUE,
    FormField,
    consent_signed,
    parse_definition,
    validate_form_data,
)

CLINIC_KEYS = [form["key"] for form in CLINIC_FORMS]


def test_fourteen_clinic_forms_beside_opd_ipd_and_photo_consent():
    assert len(CLINIC_FORMS) == 14
    assert "opd_case_paper" not in CLINIC_KEYS
    assert "ipd_case_paper" not in CLINIC_KEYS
    keys = [form["key"] for form in ALL_SEED_SCHEMAS]
    assert len(keys) == len(set(keys)) == 17


@pytest.mark.parametrize("raw", CLINIC_FORMS, ids=CLINIC_KEYS)
def test_definition_parses(raw):
    definition = parse_definition(raw)
    assert definition.key == raw["key"]
    assert definition.category in {"ipd", "clinical", "consent", "surgery"}


@pytest.mark.parametrize("raw", CLINIC_FORMS, ids=CLINIC_KEYS)
def test_clinic_forms_never_rewrite_the_patient_record(raw):
    """Only the OPD/IPD case papers register a patient. A consent or a lab sheet
    opened for an existing patient must not overwrite their demographics."""
    assert parse_definition(raw).patient_field_map() == {}


def _sample(field: FormField) -> Any:
    """A plausible answer for any field type."""
    match field.type:
        case "date":
            return "2026-11-25"
        case "time":
            return "10:30"
        case "number" | "integer":
            return field.min if field.min is not None else 1
        case "select" | "radio":
            return field.options[0].value
        case "checklist":
            return [field.options[0].value]
        case "checkbox":
            return True
        case "signature":
            return {"name": "Asha Patil", "relation": "self", "date": "2026-11-25"}
        case "table":
            return [{c.name: _sample(c) for c in field.columns or []}]
        case "yes_no_grid":
            return {row.name: field.options[0].value for row in field.grid_rows or []}
        case _:
            return "noted"


@pytest.mark.parametrize("raw", CLINIC_FORMS, ids=CLINIC_KEYS)
def test_a_filled_copy_of_every_form_submits_cleanly(raw):
    definition = parse_definition(raw)
    data = {
        name: _sample(field)
        for name, field in definition.field_map().items()
        if field.type not in {"consent_text", "static_text", "diagram", "divider", "media"}
    }
    cleaned, issues = validate_form_data(definition, data, partial=False)
    assert issues == [], issues


@pytest.mark.parametrize("raw", CLINIC_FORMS, ids=CLINIC_KEYS)
def test_a_blank_copy_cannot_be_submitted(raw):
    _, issues = validate_form_data(parse_definition(raw), {}, partial=False)
    assert issues, "an empty form must never be submittable"


@pytest.mark.parametrize("raw", CLINIC_FORMS, ids=CLINIC_KEYS)
def test_consent_wording_is_real_text_not_a_placeholder(raw):
    for _, field in parse_definition(raw).iter_fields():
        if field.type == "consent_text":
            assert field.text and len(field.text) > 80, field.name
            assert "ACTION REQUIRED" not in field.text, field.name


def test_bt_consent_wording_is_shared_with_the_ipd_folder():
    ipd = parse_definition(IPD_CASE_PAPER).field_map()["bt_consent_body"].text
    standalone = parse_definition(BT_CONSENT).field_map()["bt_consent_body"].text
    assert ipd == standalone == BT_CONSENT_TEXT
    # The printed form names Dhule; the earlier transcription had lost it.
    assert "धुळ्याला" in BT_CONSENT_TEXT


@pytest.mark.parametrize("raw", [BT_CONSENT, SURGERY_CONSENT], ids=["bt", "surgery"])
def test_signed_consents_need_their_signature(raw):
    definition = parse_definition(raw)
    assert not consent_signed(definition, {})
    required = [f for _, f in definition.iter_fields() if f.type == "signature" and f.required]
    assert required, "a consent must require at least one signature"
    _, issues = validate_form_data(definition, {"diagnosis": "x"}, partial=False)
    assert {i.field for i in issues} >= {f.name for f in required}


def test_transfer_hospital_only_asked_when_transferring():
    definition = parse_definition(
        next(f for f in CLINIC_FORMS if f["key"] == "admission_discharge_record")
    )
    field = definition.field_map()["annex_d_transfer_hospital"]
    assert field.visible_when.field == "annex_d_decision"
    assert field.visible_when.equals == "transfer_on_advice"


def test_empty_rule_ignores_renderer_defaults_on_the_new_tables():
    """What the browser posts for an untouched round sheet must still count as blank."""
    definition = parse_definition(next(f for f in CLINIC_FORMS if f["key"] == "daily_round_sheet"))
    untouched = {"rounds": [{"date": "", "round": "", "time": ""}] * 2, "admit_date": ""}
    _, issues = validate_form_data(definition, untouched, partial=False)
    assert [i.field for i in issues] == [FORM_LEVEL_ISSUE]

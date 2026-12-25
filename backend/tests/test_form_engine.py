"""The form engine is the piece everything else rests on, so it gets the tests."""

import pytest
from pydantic import ValidationError

from app.seeds.form_schemas import ALL_SEED_SCHEMAS, PHOTO_VIDEO_CONSENT
from app.seeds.ipd_case_paper import IPD_CASE_PAPER
from app.seeds.opd_case_paper import OPD_CASE_PAPER
from app.services.form_engine import (
    FORM_LEVEL_ISSUE,
    consent_signed,
    extract_patient_fields,
    parse_definition,
    validate_form_data,
)


def test_seed_definitions_parse():
    for raw in (OPD_CASE_PAPER, IPD_CASE_PAPER, PHOTO_VIDEO_CONSENT):
        definition = parse_definition(raw)
        assert definition.key == raw["key"]


def test_duplicate_field_names_rejected():
    raw = {
        "key": "dupes",
        "title": "Dupes",
        "sections": [
            {
                "id": "a",
                "fields": [
                    {"name": "pulse", "label": "Pulse"},
                    {"name": "pulse", "label": "Pulse again"},
                ],
            }
        ],
    }
    with pytest.raises(ValueError, match="duplicate field name"):
        parse_definition(raw)


def test_field_name_must_be_snake_case():
    raw = {
        "key": "bad",
        "title": "Bad",
        "sections": [{"id": "a", "fields": [{"name": "Pulse Rate", "label": "Pulse"}]}],
    }
    with pytest.raises(ValidationError):
        parse_definition(raw)


def test_select_without_options_rejected():
    raw = {
        "key": "bad",
        "title": "Bad",
        "sections": [{"id": "a", "fields": [{"name": "sex", "label": "Sex", "type": "select"}]}],
    }
    with pytest.raises(ValueError, match="needs options"):
        parse_definition(raw)


def test_required_field_enforced_on_submit_but_not_on_draft():
    definition = parse_definition(PHOTO_VIDEO_CONSENT)

    _, issues = validate_form_data(definition, {}, partial=False)
    assert any(issue.field == "scope" for issue in issues)

    _, draft_issues = validate_form_data(definition, {}, partial=True)
    assert draft_issues == []


def test_number_range_is_enforced():
    definition = parse_definition(OPD_CASE_PAPER)
    _, issues = validate_form_data(definition, {"pulse": 500}, partial=True)
    assert any("at most" in issue.message for issue in issues)


def test_numbers_are_coerced_from_form_strings():
    definition = parse_definition(OPD_CASE_PAPER)
    cleaned, issues = validate_form_data(definition, {"pulse": "88"}, partial=True)
    assert issues == []
    assert cleaned["pulse"] == 88


def test_unknown_field_is_reported():
    definition = parse_definition(OPD_CASE_PAPER)
    _, issues = validate_form_data(definition, {"not_a_field": "x"}, partial=True)
    assert any(issue.field == "not_a_field" for issue in issues)


def test_blank_table_rows_are_dropped_and_required_columns_checked():
    definition = parse_definition(OPD_CASE_PAPER)
    data = {
        "prescription": [
            {"medicine": "Tab Paracetamol", "morning": "1", "food_timing": "after", "qty": "10"},
            {
                "medicine": "",
                "morning": "",
                "afternoon": "",
                "night": "",
                "food_timing": "",
                "qty": "",
            },
            {"medicine": "", "morning": "1"},
        ]
    }
    cleaned, issues = validate_form_data(definition, data, partial=False)

    # The fully blank row vanishes; the half-filled one flags its required column.
    assert len(cleaned["prescription"]) == 2
    assert cleaned["prescription"][0]["qty"] == 10
    assert any(issue.column == "medicine" and issue.row == 2 for issue in issues)


def test_select_option_is_validated():
    definition = parse_definition(OPD_CASE_PAPER)
    _, issues = validate_form_data(
        definition, {"prescription": [{"medicine": "X", "food_timing": "midnight"}]}, partial=True
    )
    assert any("not one of" in issue.message for issue in issues)


def test_hidden_field_is_not_required():
    raw = {
        "key": "conditional",
        "title": "Conditional",
        "sections": [
            {
                "id": "a",
                "fields": [
                    {"name": "has_note", "label": "Has note", "type": "checkbox"},
                    {
                        "name": "note",
                        "label": "Note",
                        "required": True,
                        "visibleWhen": {"field": "has_note", "truthy": True},
                    },
                ],
            }
        ],
    }
    definition = parse_definition(raw)

    _, hidden_issues = validate_form_data(definition, {"has_note": False}, partial=False)
    # An unticked box alone also trips the blank-form rule (it is indistinguishable
    # from the renderer's default); what matters here is that `note` is not demanded.
    assert all(issue.field != "note" for issue in hidden_issues)

    _, shown_issues = validate_form_data(definition, {"has_note": True}, partial=False)
    assert any(issue.field == "note" for issue in shown_issues)


def test_media_field_holds_asset_ids():
    definition = parse_definition(PHOTO_VIDEO_CONSENT)
    cleaned, issues = validate_form_data(
        definition, {"consent_media": ["abc", "def"]}, partial=True
    )
    assert issues == []
    assert cleaned["consent_media"] == ["abc", "def"]


# --- pages + patient mapping ------------------------------------------------


def test_case_paper_has_two_pages_matching_the_paper_pad():
    definition = parse_definition(OPD_CASE_PAPER)
    assert definition.pages == [1, 2]
    assert [s.id for s in definition.sections_for_page(1)] == [
        "registration",
        "examination",
        "rx",
    ]
    assert [s.id for s in definition.sections_for_page(2)] == [
        "followup_examination",
        "followup_rx_1",
        "followup_rx_2",
    ]


def test_single_page_forms_still_report_one_page():
    assert parse_definition(PHOTO_VIDEO_CONSENT).pages == [1]


def test_maps_to_must_name_a_writable_patient_column():
    raw = {
        "key": "bad",
        "title": "Bad",
        "sections": [
            {
                "id": "a",
                "fields": [{"name": "x", "label": "X", "maps_to": "hashed_password"}],
            }
        ],
    }
    with pytest.raises(ValueError, match="not a writable patient column"):
        parse_definition(raw)


def test_registration_fields_map_onto_the_patient_record():
    definition = parse_definition(OPD_CASE_PAPER)
    cleaned, issues = validate_form_data(
        definition,
        {
            "patient_name": "Sunita Patil",
            "age": "29",
            "sex": "female",
            "mobile": "9876543210",
            "address": "Shirpur",
            "weight_kg": "58",
            "chief_complaint": "Fever",
        },
        partial=True,
    )
    assert issues == []

    assert extract_patient_fields(definition, cleaned) == {
        "full_name": "Sunita Patil",
        "age_years": 29,
        "sex": "female",
        "phone": "9876543210",
        "address": "Shirpur",
    }


def test_blank_answers_never_wipe_existing_demographics():
    definition = parse_definition(OPD_CASE_PAPER)
    # A draft saved from page 2 carries no registration answers at all.
    assert extract_patient_fields(definition, {"patient_name": "", "fu_pulse": 80}) == {}


# --- the IPD admission folder -----------------------------------------------


def test_ipd_case_paper_is_a_four_page_folder():
    definition = parse_definition(IPD_CASE_PAPER)
    assert definition.pages == [1, 2, 3, 4]
    assert [s.id for s in definition.sections_for_page(3)] == [
        "operation_record",
        "labour_record",
        "post_delivery",
    ]


def test_opd_offers_admission_or_surgery():
    branches = parse_definition(OPD_CASE_PAPER).next_forms
    assert [b.key for b in branches] == ["ipd_case_paper", "surgery_consent"]


def test_admission_offers_surgery_or_discharge():
    branches = parse_definition(IPD_CASE_PAPER).next_forms
    assert [b.key for b in branches] == ["surgery_consent", "admission_discharge_record"]


def test_every_follow_on_is_a_registered_form():
    """A branch to an unregistered form is a button that fails with a 404."""
    known = {raw["key"] for raw in ALL_SEED_SCHEMAS}
    for raw in ALL_SEED_SCHEMAS:
        for branch in parse_definition(raw).next_forms:
            assert branch.key in known, (raw["key"], branch.key)


def test_ipd_consents_carry_the_printed_wording():
    """Consent text is legal wording; no placeholder may reach a patient."""
    fields = parse_definition(IPD_CASE_PAPER).field_map()
    for name in ("admission_consent_body", "bt_consent_body"):
        assert "ACTION REQUIRED" not in fields[name].text
        assert len(fields[name].text) > 400


def test_ipd_rejects_an_option_that_is_not_on_the_form():
    definition = parse_definition(IPD_CASE_PAPER)
    _, issues = validate_form_data(definition, {"anaesthesia_type": "hypnosis"}, partial=True)
    assert any(issue.field == "anaesthesia_type" for issue in issues)


def test_hpe_lab_is_only_required_when_material_was_sent():
    definition = parse_definition(IPD_CASE_PAPER)
    hpe_lab = definition.field_map()["hpe_lab"]
    assert hpe_lab.visible_when is not None
    assert hpe_lab.visible_when.field == "material_for_hpe"


def test_nursing_and_drug_charts_grow_beyond_the_printed_rows():
    """The paper has five fixed drug blocks; an admission can outlast them."""
    definition = parse_definition(IPD_CASE_PAPER)
    fields = definition.field_map()
    for name in ("nursing_observations", "medications"):
        assert fields[name].type == "table"
        assert fields[name].max_rows is None


def test_a_blank_form_cannot_be_submitted():
    """The IPD folder has no required fields, so emptiness must be caught on its own."""
    definition = parse_definition(IPD_CASE_PAPER)
    # Exactly what the renderer posts for an untouched folder: structural defaults only.
    untouched = {
        "bt_consent_patient_sign": {"name": "", "relation": "", "date": ""},
        "medications": [{"drug": ""}, {"drug": ""}],
        "occupation": "",
    }
    _, issues = validate_form_data(definition, untouched, partial=False)
    assert [issue.field for issue in issues] == [FORM_LEVEL_ISSUE]


def test_a_blank_draft_is_still_saveable():
    definition = parse_definition(IPD_CASE_PAPER)
    _, issues = validate_form_data(definition, {}, partial=True)
    assert issues == []


def test_one_real_answer_makes_a_form_submittable():
    definition = parse_definition(IPD_CASE_PAPER)
    _, issues = validate_form_data(definition, {"occupation": "farmer"}, partial=False)
    assert issues == []


def test_empty_form_check_does_not_pile_onto_real_errors():
    """A form with a missing required field reports that, not also 'form is empty'."""
    definition = parse_definition(OPD_CASE_PAPER)
    _, issues = validate_form_data(definition, {}, partial=False)
    assert issues
    assert all(issue.field != FORM_LEVEL_ISSUE for issue in issues)


def test_ipd_mobile_is_bounded_like_the_patient_phone_column():
    """It writes patients.phone (32 chars); a looser form field used to 500 on save."""
    mobile = parse_definition(IPD_CASE_PAPER).field_map()["mobile"]
    assert mobile.maps_to == "phone"
    assert mobile.max_length == 32


def _signature_form(*fields):
    return parse_definition(
        {"key": "c", "title": "C", "sections": [{"id": "s", "fields": list(fields)}]}
    )


def test_seeded_consent_needs_its_required_patient_signature():
    definition = parse_definition(PHOTO_VIDEO_CONSENT)
    witness_only = {"witness_signature": {"name": "Nurse R"}}
    assert not consent_signed(definition, witness_only)
    assert consent_signed(definition, {"patient_signature": {"name": "Asha Patil"}})


def test_blank_or_whitespace_signatory_is_not_a_signature():
    definition = parse_definition(PHOTO_VIDEO_CONSENT)
    for value in ({"name": ""}, {"name": "   "}, {}, None, "Asha"):
        assert not consent_signed(definition, {"patient_signature": value})


def test_all_optional_signatures_need_at_least_one():
    definition = _signature_form(
        {"name": "a", "label": "A", "type": "signature"},
        {"name": "b", "label": "B", "type": "signature"},
    )
    assert not consent_signed(definition, {})
    assert consent_signed(definition, {"b": {"name": "Someone"}})


def test_every_required_signature_must_be_present():
    definition = _signature_form(
        {"name": "a", "label": "A", "type": "signature", "required": True},
        {"name": "b", "label": "B", "type": "signature", "required": True},
    )
    assert not consent_signed(definition, {"a": {"name": "One"}})
    assert consent_signed(definition, {"a": {"name": "One"}, "b": {"name": "Two"}})


def test_form_without_signature_fields_is_never_unsigned():
    definition = _signature_form({"name": "note", "label": "Note"})
    assert consent_signed(definition, {})

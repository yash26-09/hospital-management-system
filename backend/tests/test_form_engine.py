"""The form engine is the piece everything else rests on, so it gets the tests."""

import pytest
from pydantic import ValidationError

from app.seeds.form_schemas import PHOTO_VIDEO_CONSENT
from app.seeds.ipd_case_paper import IPD_CASE_PAPER
from app.seeds.opd_case_paper import OPD_CASE_PAPER
from app.services.form_engine import (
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
    assert hidden_issues == []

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


def test_opd_hands_off_to_the_admission_folder():
    assert parse_definition(OPD_CASE_PAPER).next_form_key == IPD_CASE_PAPER["key"]
    # The admission folder is the end of the chain - it must not loop back.
    assert parse_definition(IPD_CASE_PAPER).next_form_key is None


def test_admission_consent_wording_is_flagged_not_invented():
    """Consent text is legal wording; a placeholder must stay obviously a placeholder."""
    fields = parse_definition(IPD_CASE_PAPER).field_map()
    assert "ACTION REQUIRED" in fields["admission_consent_body"].text
    # The B.T. consent was legible on the printed form, so it carries real text.
    assert len(fields["bt_consent_body"].text) > 400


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

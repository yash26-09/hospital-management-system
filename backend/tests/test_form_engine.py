"""The form engine is the piece everything else rests on, so it gets the tests."""

import pytest
from pydantic import ValidationError

from app.seeds.consultation_record import CONSULTATION_RECORD
from app.seeds.discharge_summary import DISCHARGE_SUMMARY
from app.seeds.form_schemas import ALL_SEED_SCHEMAS, PHOTO_VIDEO_CONSENT
from app.seeds.ipd_case_paper import IPD_CASE_PAPER
from app.seeds.opd_case_paper import OPD_CASE_PAPER
from app.seeds.translations import coverage
from app.services.form_engine import (
    extract_patient_fields,
    parse_definition,
    validate_form_data,
)


def test_seed_definitions_parse():
    for raw in (
        OPD_CASE_PAPER,
        IPD_CASE_PAPER,
        DISCHARGE_SUMMARY,
        CONSULTATION_RECORD,
        PHOTO_VIDEO_CONSENT,
    ):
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


# --- discharge card & appendices --------------------------------------------


def test_discharge_outcomes_match_the_printed_list():
    fields = parse_definition(DISCHARGE_SUMMARY).field_map()
    assert [option.value for option in fields["outcome"].options] == [
        "cured",
        "relieved",
        "unrelieved",
        "absconded",
        "died",
    ]
    # The card prints both scripts, so both must survive into the PDF.
    assert all(option.label_mr for option in fields["outcome"].options)


def test_appendix_c_keeps_all_ten_numbered_clauses():
    fields = parse_definition(DISCHARGE_SUMMARY).field_map()
    grid = fields["appendix_c_answers"]
    assert [row.name for row in grid.grid_rows] == [f"clause_{i}" for i in range(1, 11)]
    assert [option.label_mr for option in grid.options] == ["होय", "नाही"]


def test_illegible_consent_wording_stays_an_obvious_placeholder():
    fields = parse_definition(DISCHARGE_SUMMARY).field_map()
    for name in ("appendix_c_body", "appendix_d_body"):
        assert "ACTION REQUIRED" in fields[name].text
    # परिशिष्ट ब was legible, so it carries real text plus a check-me marker.
    assert "अनामत रक्कम" in fields["appendix_b_body"].text


def test_appendix_d_is_what_authorises_media_on_this_sheet():
    definition = parse_definition(DISCHARGE_SUMMARY)
    assert definition.unlocks_media is True
    assert [field.name for field in definition.media_fields()] == ["appendix_d_media"]


def test_discharge_records_next_of_kin_on_the_patient():
    definition = parse_definition(DISCHARGE_SUMMARY)
    assert definition.patient_field_map()["next_of_kin_name"] == "guardian_name"


# --- translations ------------------------------------------------------------


#: Minimum share of each form's labels that carries a translation.
#:
#: These differ because the forms do. The discharge card is plain language, so
#: it translates fully. The consultation folder is mostly lab names (S.G.O.T.,
#: VDRL) and clinical terminology (Dysphagia, Orthopnoea) that clinicians write
#: in English in every language - translating those would make it harder to
#: read, not easier. A low number here is a property of the sheet, not a gap.
MIN_TRANSLATED_SHARE = {
    "opd_case_paper": 0.55,
    "ipd_case_paper": 0.80,
    "discharge_summary": 1.0,
    "consultation_record": 0.30,
    "photo_video_consent": 1.0,
}


def test_every_form_offers_all_three_languages():
    """English is authored; Marathi and Hindi come from the shared glossary."""
    for raw in ALL_SEED_SCHEMAS:
        stats = coverage(raw)
        assert stats["total"] > 0, raw["key"]
        floor = MIN_TRANSLATED_SHARE[raw["key"]]
        assert stats["mr"] / stats["total"] >= floor, (raw["key"], stats)
        assert stats["hi"] / stats["total"] >= floor, (raw["key"], stats)


def test_a_translated_label_always_has_both_languages():
    """A Hindi user must never see English where a Marathi user sees Marathi."""
    for raw in ALL_SEED_SCHEMAS:
        for section in raw["sections"]:
            for field in section["fields"]:
                if field.get("type") in {"consent_text", "static_text"}:
                    continue
                assert bool(field.get("label_mr")) == bool(field.get("label_hi")), (
                    raw["key"],
                    field["name"],
                )


def test_translated_labels_survive_schema_validation():
    for raw in ALL_SEED_SCHEMAS:
        definition = parse_definition(raw)
        for field in definition.field_map().values():
            if field.label_mr:
                assert field.label_mr.strip()
            if field.label_hi:
                assert field.label_hi.strip()


def test_consent_wording_is_never_machine_translated():
    """Legal text a patient signs must not be paraphrased by a glossary."""
    for raw in ALL_SEED_SCHEMAS:
        for section in raw["sections"]:
            for field in section["fields"]:
                if field.get("type") in {"consent_text", "static_text"}:
                    # The glossary must not have invented a translated body.
                    assert "text_hi" not in field or field.get("text_hi") is None


def test_clinical_abbreviations_stay_untranslated():
    """B.P. is B.P. in every language - transliterating it helps nobody."""
    fields = parse_definition(IPD_CASE_PAPER).field_map()
    assert fields["gc_bp"].label_hi in (None, fields["gc_bp"].label)
    assert fields["lmp"].label_hi in (None, fields["lmp"].label)


def test_glossary_fills_marathi_and_hindi_together():
    """A label is either translated into both languages or neither."""
    for raw in ALL_SEED_SCHEMAS:
        for section in raw["sections"]:
            for field in section["fields"]:
                if field.get("type") in {"consent_text", "static_text"}:
                    continue
                if field.get("label_hi"):
                    assert field.get("label_mr"), field["label"]


def test_yes_no_grid_options_are_translated():
    """The होय / नाही legend belongs to the options, not the field name."""
    grid = parse_definition(DISCHARGE_SUMMARY).field_map()["appendix_c_answers"]
    assert [(o.label, o.label_mr, o.label_hi) for o in grid.options] == [
        ("Yes", "होय", "हाँ"),
        ("No", "नाही", "नहीं"),
    ]
    assert grid.label_mr == "कलमांची उत्तरे"
    assert grid.label_hi == "खंडों के उत्तर"


# --- the consultation folder -------------------------------------------------


def test_consultation_record_is_a_four_sheet_folder():
    definition = parse_definition(CONSULTATION_RECORD)
    assert definition.pages == [1, 2, 3, 4]
    assert [s.id for s in definition.sections_for_page(4)] == [
        "inv_haematology",
        "inv_biochemistry",
        "inv_serology",
        "inv_samples_imaging",
    ]


def test_surgical_consent_carries_all_five_clauses_and_a_verify_marker():
    text = parse_definition(CONSULTATION_RECORD).field_map()["sc_consent_body"].text
    for numeral in ("१)", "२)", "३)", "४)", "५)"):
        assert numeral in text
    assert "VERIFY" in text


def test_surgical_consent_needs_a_patient_signature():
    field = parse_definition(CONSULTATION_RECORD).field_map()["sc_patient_sign"]
    assert field.required is True
    _, issues = validate_form_data(parse_definition(CONSULTATION_RECORD), {}, partial=False)
    assert any(issue.field == "sc_patient_sign" for issue in issues)


def test_systemic_review_pairs_each_checklist_with_a_notes_line():
    """A printed keyword list can never cover everything the doctor saw."""
    fields = parse_definition(CONSULTATION_RECORD).field_map()
    for system in ("sr_general", "sr_skin", "sr_cardiac", "sr_gi", "sr_urinary"):
        assert fields[f"{system}_findings"].type == "checklist"
        assert fields[f"{system}_notes"].type == "text"


def test_investigation_panel_matches_the_printed_sheet():
    fields = parse_definition(CONSULTATION_RECORD).field_map()
    for test in ("inv_hb", "inv_sgot", "inv_vdrl", "inv_widal", "inv_hiv", "inv_se_amy"):
        assert test in fields, test
    assert fields["inv_hb"].unit == "gm%"


def test_systemic_review_rejects_a_finding_that_is_not_printed():
    definition = parse_definition(CONSULTATION_RECORD)
    _, issues = validate_form_data(
        definition, {"sr_skin_findings": ["not_on_the_sheet"]}, partial=True
    )
    assert any(issue.field == "sr_skin_findings" for issue in issues)


# --- what happens next is a choice ------------------------------------------


def test_opd_offers_admission_or_surgery_and_assumes_neither():
    branches = parse_definition(OPD_CASE_PAPER).next_forms
    assert {b.key for b in branches} == {"ipd_case_paper", "consultation_record"}
    # Labels name the clinical decision, not the paperwork.
    assert any("surgery" in b.label.lower() for b in branches)
    assert all(b.label_mr and b.label_hi for b in branches)


def test_admission_offers_surgery_or_discharge():
    assert {b.key for b in parse_definition(IPD_CASE_PAPER).next_forms} == {
        "consultation_record",
        "discharge_summary",
    }


def test_surgical_folder_is_never_offered_by_default():
    """It opens only when somebody chooses "Patient is going for surgery"."""
    definition = parse_definition(CONSULTATION_RECORD)
    assert definition.opened_by_choice is True
    # ...and no other form is hidden, so the rest stay pickable as usual.
    for raw in ALL_SEED_SCHEMAS:
        if raw["key"] != "consultation_record":
            assert parse_definition(raw).opened_by_choice is False, raw["key"]


def test_single_next_form_key_is_folded_into_the_branch_list():
    raw = {
        "key": "shorthand",
        "title": "Shorthand",
        "next_form_key": "somewhere_else",
        "sections": [],
    }
    branches = parse_definition(raw).next_forms
    assert [b.key for b in branches] == ["somewhere_else"]


def test_a_form_cannot_follow_itself():
    raw = {
        "key": "loop",
        "title": "Loop",
        "next_forms": [{"key": "loop", "label": "Again"}],
        "sections": [],
    }
    with pytest.raises(ValueError, match="cannot follow itself"):
        parse_definition(raw)


def test_duplicate_branches_are_rejected():
    raw = {
        "key": "dupe",
        "title": "Dupe",
        "next_forms": [
            {"key": "other", "label": "One way"},
            {"key": "other", "label": "Same way"},
        ],
        "sections": [],
    }
    with pytest.raises(ValueError, match="same next form twice"):
        parse_definition(raw)


def test_every_branch_points_at_a_form_that_exists():
    known = {raw["key"] for raw in ALL_SEED_SCHEMAS}
    for raw in ALL_SEED_SCHEMAS:
        for branch in parse_definition(raw).next_forms:
            assert branch.key in known, (raw["key"], branch.key)

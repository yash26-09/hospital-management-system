"""The medicine list behind the Rx picker."""

import typing

import pytest
from pydantic import ValidationError

from app.schemas.medicine import DosageForm, MedicineCreate, medicine_label
from app.seeds.ipd_case_paper import IPD_CASE_PAPER
from app.seeds.medicines import SAMPLE_MEDICINES
from app.seeds.opd_case_paper import OPD_CASE_PAPER
from app.services.form_engine import parse_definition, validate_form_data


def test_label_reads_like_a_handwritten_prescription():
    assert medicine_label("Paracetamol", "Tablet", "500 mg") == "Tab. Paracetamol 500 mg"
    assert medicine_label("Ceftriaxone", "Injection", "1 g") == "Inj. Ceftriaxone 1 g"
    assert medicine_label("ORS", "Sachet", None) == "Sachet ORS"
    assert medicine_label("Herbal mix", "Other", None) == "Herbal mix"


def test_input_is_tidied_and_blank_optionals_become_null():
    medicine = MedicineCreate(name="  Dolo   650 ", generic_name="  ", strength="")
    assert medicine.name == "Dolo 650"
    assert medicine.generic_name is None
    assert medicine.strength is None
    assert medicine.dosage_form == "Tablet"


def test_unknown_dosage_form_is_rejected():
    with pytest.raises(ValidationError):
        MedicineCreate(name="X", dosage_form="Potion")


def test_samples_are_valid_and_unique():
    allowed = set(typing.get_args(DosageForm))
    seen = set()
    for name, _generic, form, strength in SAMPLE_MEDICINES:
        assert form in allowed, (name, form)
        key = (name.lower(), form, (strength or "").lower())
        assert key not in seen, f"duplicate sample {key}"
        seen.add(key)
    assert len(SAMPLE_MEDICINES) >= 40


def _columns(definition, table_name):
    return {c.name: c for c in definition.field_map()[table_name].columns}


def test_every_opd_rx_block_suggests_medicines():
    definition = parse_definition(OPD_CASE_PAPER)
    for table in ("prescription", "fu1_prescription", "fu2_prescription"):
        assert _columns(definition, table)["medicine"].suggest == "medicines"


def test_ipd_drug_chart_suggests_medicines():
    definition = parse_definition(IPD_CASE_PAPER)
    assert _columns(definition, "medications")["drug"].suggest == "medicines"


def test_a_picked_or_typed_medicine_is_stored_as_plain_text():
    """A pick only fills the box; an unlisted medicine typed by hand is just as valid."""
    definition = parse_definition(OPD_CASE_PAPER)
    rows = [{"medicine": "Tab. Paracetamol 500 mg"}, {"medicine": "Some unlisted tonic"}]
    cleaned, issues = validate_form_data(definition, {"prescription": rows}, partial=True)
    assert issues == []
    assert [r["medicine"] for r in cleaned["prescription"]] == [r["medicine"] for r in rows]


def test_suggest_is_only_allowed_on_text_fields():
    bad = {
        "key": "x",
        "title": "X",
        "sections": [
            {
                "id": "s",
                "fields": [
                    {"name": "dose", "label": "Dose", "type": "number", "suggest": "medicines"}
                ],
            }
        ],
    }
    with pytest.raises(ValueError, match="only works on text"):
        parse_definition(bad)

    bad_column = {
        "key": "y",
        "title": "Y",
        "sections": [
            {
                "id": "s",
                "fields": [
                    {
                        "name": "rx",
                        "label": "Rx",
                        "type": "table",
                        "columns": [
                            {
                                "name": "qty",
                                "label": "Qty",
                                "type": "integer",
                                "suggest": "medicines",
                            }
                        ],
                    }
                ],
            }
        ],
    }
    with pytest.raises(ValueError, match="only works on text"):
        parse_definition(bad_column)

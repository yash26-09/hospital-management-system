"""Full Aadhaar, the B.P. / R.S. row, and reference diagrams."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from app.schemas.patient import PatientCreate, PatientUpdate
from app.seeds.clinical_sheets import SYSTEMIC_REVIEW
from app.seeds.opd_case_paper import OPD_CASE_PAPER
from app.services.form_engine import extract_patient_fields, parse_definition


def test_full_aadhaar_reaches_the_patient_record_as_digits():
    changes = extract_patient_fields(
        parse_definition(OPD_CASE_PAPER), {"aadhaar_number": "1234 5678 9012"}
    )
    assert PatientUpdate(**changes).aadhaar_number == "123456789012"


@pytest.mark.parametrize("value", ["9012", "1234 5678 901", "1234567890123", "12345678901a"])
def test_incomplete_aadhaar_is_refused(value):
    with pytest.raises(ValidationError, match="must be 12 digits"):
        PatientCreate(full_name="Asha", aadhaar_number=value)


@pytest.mark.parametrize("prefix", ["", "fu_"])
def test_rs_sits_right_after_bp(prefix):
    names = [f.name for _, f in parse_definition(OPD_CASE_PAPER).iter_fields()]
    assert names[names.index(f"{prefix}bp") + 1] == f"{prefix}respiratory_system"
    assert f"{prefix}bp_diastolic" not in names


def test_obstetric_history_sits_right_under_cardiac():
    definition = parse_definition(SYSTEMIC_REVIEW)
    assert [section.id for section in definition.sections] == [
        "history",
        "systems",
        "obstetric",
        "systems_continued",
        "abdomen",
        "gynaec",
    ]
    names = [f.name for _, f in definition.iter_fields()]
    assert names[names.index("cardiac_pericardial_rub") + 1] == "lmp"
    assert names.index("respiratory_diagram") + 1 == names.index("respiratory")
    assert names.index("respiratory") < names.index("cardiac")
    assert names.index("abdomen_diagram") < names.index("abdomen_tenderness")


@pytest.mark.parametrize("image", [None, "../secret.png", "https://x.example/a.png", "a.html"])
def test_a_diagram_can_only_name_a_bundled_picture(image):
    field = {"name": "d", "label": "D", "type": "diagram", "image": image}
    raw = {"key": "k", "title": "K", "sections": [{"id": "s", "fields": [field]}]}
    with pytest.raises(ValueError, match="needs an image"):
        parse_definition(raw)


def test_every_diagram_file_exists():
    folder = Path(__file__).resolve().parents[2] / "frontend" / "public" / "diagrams"
    if not folder.is_dir():
        pytest.skip("frontend is not mounted in the API container")
    for _, field in parse_definition(SYSTEMIC_REVIEW).iter_fields():
        if field.type == "diagram":
            assert (folder / field.image).is_file(), field.image

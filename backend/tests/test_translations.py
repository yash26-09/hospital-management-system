"""Marathi and Hindi labels on the seeded forms."""

import re

import pytest

from app.seeds.form_schemas import ALL_SEED_SCHEMAS
from app.seeds.translations import GLOSSARY, TITLE_GLOSSARY
from app.services.form_engine import parse_definition

KEYS = [raw["key"] for raw in ALL_SEED_SCHEMAS]
DEVANAGARI = re.compile(r"[\u0900-\u097f]")


@pytest.mark.parametrize("raw", ALL_SEED_SCHEMAS, ids=KEYS)
def test_every_known_label_reaches_the_form_in_both_languages(raw):
    definition = parse_definition(raw)
    assert definition.title_mr and definition.title_hi
    for section, field in definition.iter_fields():
        if section.title in TITLE_GLOSSARY:
            assert section.title_mr and section.title_hi, section.id
        if field.type in {"consent_text", "static_text"}:
            continue
        for item in [field, *(field.options or []), *(field.columns or [])]:
            if item.label in GLOSSARY:
                assert item.label_mr and item.label_hi, item.label


@pytest.mark.parametrize("raw", ALL_SEED_SCHEMAS, ids=KEYS)
def test_headings_are_english_with_the_translation_beside_them(raw):
    """Swapped, choosing Marathi would show the English heading and vice versa."""
    for section in parse_definition(raw).sections:
        assert not DEVANAGARI.search(section.title or ""), section.id
        if section.title_mr:
            assert DEVANAGARI.search(section.title_mr), section.id


@pytest.mark.parametrize("raw", ALL_SEED_SCHEMAS, ids=KEYS)
def test_legal_wording_is_never_translated_by_the_glossary(raw):
    for _, field in parse_definition(raw).iter_fields():
        if field.type in {"consent_text", "static_text"}:
            assert field.text_hi is None, field.name

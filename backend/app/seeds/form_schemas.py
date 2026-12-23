"""Seeded form definitions.

`OPD_CASE_PAPER` is the clinic's real two-sheet pad (see opd_case_paper.py).
`PHOTO_VIDEO_CONSENT` is the consent that unlocks media upload, and doubles as
the example exercising consent_text / signature / media. Further paper forms are
added as schema rows, not code: `python -m app.cli import-schema form.json`.
"""

from __future__ import annotations

from typing import Any

from app.seeds.consultation_record import CONSULTATION_RECORD
from app.seeds.discharge_summary import DISCHARGE_SUMMARY
from app.seeds.ipd_case_paper import IPD_CASE_PAPER
from app.seeds.opd_case_paper import OPD_CASE_PAPER
from app.seeds.translations import localize

PHOTO_VIDEO_CONSENT: dict[str, Any] = {
    "key": "photo_video_consent",
    "title": "Photography & Audio-Visual Recording Consent",
    "title_mr": "छायाचित्रण व ध्वनिचित्रमुद्रण संमती",
    "version": 1,
    "category": "consent",
    "unlocks_media": True,
    "description": (
        "Signing this form is what authorises image/video capture for this patient - "
        "the upload field below only accepts files once the consent is signed."
    ),
    "sections": [
        {
            "id": "consent",
            "title": "Consent",
            "columns": 1,
            "fields": [
                {
                    "name": "consent_body",
                    "label": "Declaration",
                    "type": "consent_text",
                    "text": (
                        "I give my permission for photographs and audio-visual recordings "
                        "(Photographs / Transparencies / Audio-Visual Tapes) to be made of me "
                        "or of my relative during examination, treatment or surgery, and for "
                        "these to be used for medical records, teaching and medical publication. "
                        "I understand that my identity will not be disclosed without my further "
                        "written permission."
                    ),
                    "text_mr": (
                        "माझे / माझ्या नातेवाईकाचे तपासणी, उपचार अथवा शस्त्रक्रियेदरम्यान छायाचित्रण "
                        "व ध्वनिचित्रमुद्रण करण्यास आणि ते वैद्यकीय नोंद, अध्यापन व वैद्यकीय "
                        "प्रकाशनासाठी वापरण्यास माझी संमती आहे."
                    ),
                },
                {
                    "name": "scope",
                    "label": "Permitted use",
                    "type": "checklist",
                    "required": True,
                    "options": [
                        {"value": "medical_record", "label": "Medical record"},
                        {"value": "teaching", "label": "Teaching"},
                        {"value": "publication", "label": "Medical publication"},
                    ],
                },
                {
                    "name": "childbirth_recording",
                    "label": "Includes recording of childbirth",
                    "type": "checkbox",
                    "width": "half",
                },
                {
                    "name": "childbirth_note",
                    "label": "Additional note for childbirth recording",
                    "type": "textarea",
                    "rows": 2,
                    "visibleWhen": {"field": "childbirth_recording", "truthy": True},
                },
            ],
        },
        {
            "id": "signatures",
            "title": "Signatures",
            "columns": 2,
            "fields": [
                {
                    "name": "patient_signature",
                    "label": "Patient / guardian signature",
                    "type": "signature",
                    "required": True,
                    "width": "half",
                },
                {
                    "name": "witness_signature",
                    "label": "Witness signature",
                    "type": "signature",
                    "width": "half",
                },
            ],
        },
        {
            "id": "attachments",
            "title": "Consent media",
            "columns": 1,
            "fields": [
                {
                    "name": "consent_media",
                    "label": "Photographs / video",
                    "type": "media",
                    "accept": ["image", "video"],
                    "multiple": True,
                    "help": (
                        "Uploads go straight to secure storage. "
                        "Available once the consent above is signed."
                    ),
                }
            ],
        },
    ],
}


#: Every seeded form, with Marathi and Hindi filled in from the shared glossary.
#: Forms are authored in English; `localize` supplies the other two languages so
#: a new form does not have to repeat translations that already exist.
ALL_SEED_SCHEMAS: list[dict[str, Any]] = [
    localize(raw)
    for raw in (
        OPD_CASE_PAPER,
        IPD_CASE_PAPER,
        DISCHARGE_SUMMARY,
        CONSULTATION_RECORD,
        PHOTO_VIDEO_CONSENT,
    )
]

#: The form the "New patient" button opens. Registration and the first case
#: paper are one act of filling on paper, so they are one form here too.
INTAKE_FORM_KEY = OPD_CASE_PAPER["key"]

"""Discharge card and its four appendices, as a schema.

Digitises the two-sided discharge sheet:

  Page 1 - the discharge card (admission/discharge dates and hours, patient and
           next-of-kin details, provisional and final diagnosis, outcome),
           परिशिष्ट अ (treating-period declaration) and परिशिष्ट ब (agreement to
           settle charges and bills).
  Page 2 - परिशिष्ट क (आश्वासनी पत्र - the numbered undertakings) and
           परिशिष्ट ड (statement on photography / audio-visual recording).

Opened from the IPD admission folder via its `next_form_key`.

CONSENT WORDING
---------------
परिशिष्ट ब is transcribed from the printed sheet and should be checked against it.
परिशिष्ट क and परिशिष्ट ड were not legible in the supplied photograph and carry
placeholders: their exact printed wording must be pasted in before the form is
used with a patient. Consent and undertaking text is never paraphrased or
invented - a patient signs against whatever is on screen.
"""

from __future__ import annotations

from typing import Any

NEEDS_PRINTED_WORDING = (
    "[ छापील मजकूर येथे जसाच्या तसा भरावा. ]\n\n"
    "[ ACTION REQUIRED: this wording was not legible in the photograph supplied. "
    "Paste the exact text from the printed sheet before using this form with a "
    "patient. ]"
)

#: परिशिष्ट ब - legible on the printed discharge card. Verify before go-live.
APPENDIX_B_TEXT = (
    "मला / आम्हाला संभाव्य खर्चाची कल्पना देण्यात आली. मी / आम्ही रुग्णालयात येणारा "
    "सर्वसाधारण दैनंदिन खर्च, त्याप्रमाणे तपासण्या, सर्व उपचार व औषधे यासाठी होणारा "
    "खर्च भरण्याचे कबूल करतो.\n\n"
    "मी / आम्ही आवश्यक ती अनामत रक्कम भरण्याचे व साप्ताहिक व अंतिम बिल भरण्याचे "
    "आपखुशीने मान्य करतो.\n\n"
    "[ VERIFY: transcribed from the photograph - check word for word against the "
    "printed sheet. ]"
)

APPENDIX_A_TEXT = (
    "मी / आम्ही या रुग्णास खाली नोंदवलेल्या दिनांकांदरम्यान औषधोपचार करीत आहे / आहोत. "
    "आज रोजी घरी जाण्यास परवानगी देत आहे / आहोत."
)

OUTCOME_OPTIONS = [
    {"value": "cured", "label": "Cured", "label_mr": "संपूर्ण बरा झाला"},
    {"value": "relieved", "label": "Relieved", "label_mr": "सुधारणा झाली"},
    {"value": "unrelieved", "label": "Unrelieved", "label_mr": "मुळीच सुधारणा झाली नाही"},
    {"value": "absconded", "label": "Absconded", "label_mr": "पळाला"},
    {"value": "died", "label": "Died", "label_mr": "मृत्यु पावला"},
]

#: परिशिष्ट क prints ten numbered undertakings, several answered होय / नाही.
#: The clause bodies live in the consent block above the grid; these rows only
#: record the answers, so the numbering survives even before the text is pasted.
APPENDIX_C_CLAUSES = [
    {"name": f"clause_{index}", "label": f"कलम {index} / Clause {index}"} for index in range(1, 11)
]

YES_NO_MR = [
    {"value": "yes", "label": "Yes", "label_mr": "होय"},
    {"value": "no", "label": "No", "label_mr": "नाही"},
]


DISCHARGE_SUMMARY: dict[str, Any] = {
    "key": "discharge_summary",
    "title": "Discharge Card & Appendices",
    "title_mr": "डिस्चार्ज कार्ड व परिशिष्टे",
    "version": 1,
    "category": "discharge",
    "description": (
        "The discharge card with परिशिष्ट अ and ब on page 1, and the undertakings "
        "(परिशिष्ट क) and photography statement (परिशिष्ट ड) on page 2."
    ),
    # परिशिष्ट ड is the photography / audio-visual consent, so signing this sheet
    # is what authorises media capture for the patient.
    "unlocks_media": True,
    "sections": [
        # ------------------------------------------------------------------
        # Page 1 - discharge card
        # ------------------------------------------------------------------
        {
            "id": "discharge_card",
            "page": 1,
            "title": "Discharge card",
            "title_mr": "डिस्चार्ज कार्ड",
            "columns": 4,
            "fields": [
                {
                    "name": "admission_date",
                    "label": "Admission date",
                    "label_mr": "दाखल दिनांक",
                    "type": "date",
                    "width": "quarter",
                },
                {
                    "name": "admission_hour",
                    "label": "Admission hour",
                    "label_mr": "दाखल केल्याची वेळ",
                    "type": "time",
                    "width": "quarter",
                },
                {
                    "name": "discharge_date",
                    "label": "Discharge date",
                    "label_mr": "सोडल्याचा दिनांक",
                    "type": "date",
                    "width": "quarter",
                },
                {
                    "name": "discharge_hour",
                    "label": "Discharge hour",
                    "label_mr": "सोडल्याची वेळ",
                    "type": "time",
                    "width": "quarter",
                },
                {
                    "name": "patient_name",
                    "label": "Name",
                    "label_mr": "संपूर्ण नांव",
                    "type": "text",
                    "width": "half",
                },
                {
                    "name": "age",
                    "label": "Age",
                    "label_mr": "वय",
                    "type": "integer",
                    "width": "quarter",
                    "min": 0,
                    "max": 130,
                    "maps_to": "age_years",
                },
                {
                    "name": "sex",
                    "label": "Sex",
                    "label_mr": "लिंग",
                    "type": "radio",
                    "width": "quarter",
                    "maps_to": "sex",
                    "options": [
                        {"value": "male", "label": "M", "label_mr": "पु."},
                        {"value": "female", "label": "F", "label_mr": "स्त्री"},
                        {"value": "other", "label": "Other"},
                    ],
                },
                {
                    "name": "address",
                    "label": "Address",
                    "label_mr": "पत्ता",
                    "type": "textarea",
                    "rows": 2,
                    "width": "half",
                    "maps_to": "address",
                },
                {
                    "name": "occupation",
                    "label": "Occupation",
                    "label_mr": "व्यवसाय",
                    "type": "text",
                    "width": "half",
                },
                {
                    "name": "next_of_kin_name",
                    "label": "Next of kin",
                    "label_mr": "जवळच्या नातेवाईकाचे नांव",
                    "type": "text",
                    "width": "half",
                    "maps_to": "guardian_name",
                },
                {
                    "name": "next_of_kin_address",
                    "label": "Next of kin address",
                    "label_mr": "पत्ता",
                    "type": "textarea",
                    "rows": 2,
                    "width": "half",
                },
                {
                    "name": "referred_by",
                    "label": "Referred by",
                    "label_mr": "कोणी पाठविले",
                    "type": "text",
                    "width": "half",
                },
                {
                    "name": "provisional_diagnosis",
                    "label": "Provisional diagnosis",
                    "type": "textarea",
                    "rows": 2,
                    "width": "half",
                },
                {
                    "name": "final_diagnosis",
                    "label": "Final diagnosis",
                    "label_mr": "निदान",
                    "type": "textarea",
                    "rows": 2,
                    "width": "full",
                },
                {
                    "name": "outcome",
                    "label": "Condition on discharge",
                    "type": "radio",
                    "width": "full",
                    "options": OUTCOME_OPTIONS,
                },
                {
                    "name": "discharging_doctor_sign",
                    "label": "Signature",
                    "label_mr": "सही",
                    "type": "signature",
                    "width": "half",
                },
            ],
        },
        {
            "id": "appendix_a",
            "page": 1,
            "title": "परिशिष्ट अ",
            "title_mr": "Treating period declaration",
            "columns": 4,
            "fields": [
                {
                    "name": "appendix_a_body",
                    "label": "Declaration",
                    "type": "consent_text",
                    "text": APPENDIX_A_TEXT,
                },
                {
                    "name": "treated_from",
                    "label": "Treated from",
                    "label_mr": "दि.",
                    "type": "date",
                    "width": "quarter",
                },
                {
                    "name": "treated_to",
                    "label": "Treated to",
                    "label_mr": "ते दि.",
                    "type": "date",
                    "width": "quarter",
                },
                {
                    "name": "appendix_a_final_diagnosis",
                    "label": "Final diagnosis",
                    "type": "text",
                    "width": "half",
                },
                {
                    "name": "specialist_officer",
                    "label": "Specialist medical officer",
                    "label_mr": "तज्ञ वैद्यकीय अधिकारी डॉ.",
                    "type": "text",
                    "width": "half",
                },
                {
                    "name": "appendix_a_sign",
                    "label": "Signature",
                    "label_mr": "स्वाक्षरी",
                    "type": "signature",
                    "width": "quarter",
                },
                {
                    "name": "appendix_a_time",
                    "label": "Time",
                    "label_mr": "वेळ",
                    "type": "time",
                    "width": "quarter",
                },
            ],
        },
        {
            "id": "appendix_b",
            "page": 1,
            "title": "परिशिष्ट ब",
            "title_mr": "खर्च व बिले चुकती करण्याची संमती",
            "columns": 4,
            "fields": [
                {
                    "name": "appendix_b_body",
                    "label": "Agreement to settle charges",
                    "type": "consent_text",
                    "text": APPENDIX_B_TEXT,
                },
                {
                    "name": "payer_name",
                    "label": "Name",
                    "label_mr": "नांव",
                    "type": "text",
                    "width": "half",
                },
                {
                    "name": "payer_relation",
                    "label": "Relation to patient",
                    "label_mr": "रुग्णाशी नाते",
                    "type": "text",
                    "width": "quarter",
                },
                {
                    "name": "payer_sign",
                    "label": "Signature / thumb impression",
                    "label_mr": "नातेवाईकाची सही / अंगठा",
                    "type": "signature",
                    "width": "quarter",
                },
                {
                    "name": "payer_address",
                    "label": "Address",
                    "label_mr": "पत्ता",
                    "type": "textarea",
                    "rows": 2,
                    "width": "half",
                },
                {
                    "name": "appendix_b_date",
                    "label": "Date",
                    "label_mr": "तारीख",
                    "type": "date",
                    "width": "quarter",
                },
                {
                    "name": "appendix_b_time",
                    "label": "Time",
                    "label_mr": "वेळ",
                    "type": "time",
                    "width": "quarter",
                },
            ],
        },
        # ------------------------------------------------------------------
        # Page 2 - परिशिष्ट क and ड
        # ------------------------------------------------------------------
        {
            "id": "appendix_c",
            "page": 2,
            "title": "परिशिष्ट क",
            "title_mr": "आश्वासनी पत्र (स्वखुशीने)",
            "columns": 4,
            "fields": [
                {
                    "name": "appendix_c_date",
                    "label": "Date",
                    "label_mr": "तारीख",
                    "type": "date",
                    "width": "quarter",
                },
                {
                    "name": "appendix_c_body",
                    "label": "आश्वासनी पत्र - printed clauses",
                    "type": "consent_text",
                    "text": NEEDS_PRINTED_WORDING,
                },
                {
                    "name": "appendix_c_answers",
                    # Marathi and Hindi come from the shared glossary; the
                    # होय / नाही legend belongs to the options, not the field name.
                    "label": "Clause responses",
                    "type": "yes_no_grid",
                    "options": YES_NO_MR,
                    "grid_rows": APPENDIX_C_CLAUSES,
                },
                {
                    "name": "appendix_c_name",
                    "label": "Name",
                    "label_mr": "नांव",
                    "type": "text",
                    "width": "half",
                },
                {
                    "name": "appendix_c_relation",
                    "label": "Relation",
                    "label_mr": "नाते",
                    "type": "text",
                    "width": "quarter",
                },
                {
                    "name": "appendix_c_mobile",
                    "label": "Mobile",
                    "label_mr": "मोबाईल नं.",
                    "type": "text",
                    "width": "quarter",
                },
                {
                    "name": "appendix_c_address",
                    "label": "Address",
                    "label_mr": "पत्ता",
                    "type": "textarea",
                    "rows": 2,
                    "width": "half",
                },
                {
                    "name": "appendix_c_sign",
                    "label": "Signature",
                    "label_mr": "स्वाक्षरी",
                    "type": "signature",
                    "width": "quarter",
                },
                {
                    "name": "appendix_c_witness_sign",
                    "label": "Witness",
                    "label_mr": "साक्षीदार",
                    "type": "signature",
                    "width": "quarter",
                },
            ],
        },
        {
            "id": "appendix_d",
            "page": 2,
            "title": "परिशिष्ट ड",
            "title_mr": "छायाचित्रण व ध्वनिचित्रमुद्रणाबद्दल निवेदन",
            "columns": 4,
            "fields": [
                {
                    "name": "appendix_d_body",
                    "label": "Statement on photography / audio-visual recording",
                    "type": "consent_text",
                    "text": NEEDS_PRINTED_WORDING,
                },
                {
                    "name": "appendix_d_permission",
                    "label": "Permission given",
                    "label_mr": "परवानगी",
                    "type": "radio",
                    "width": "half",
                    "options": YES_NO_MR,
                },
                {
                    "name": "appendix_d_name",
                    "label": "Name",
                    "label_mr": "नांव",
                    "type": "text",
                    "width": "half",
                },
                {
                    "name": "appendix_d_relation",
                    "label": "Relation",
                    "label_mr": "नाते",
                    "type": "text",
                    "width": "quarter",
                },
                {
                    "name": "appendix_d_date",
                    "label": "Date",
                    "label_mr": "तारीख",
                    "type": "date",
                    "width": "quarter",
                },
                {
                    "name": "appendix_d_time",
                    "label": "Time",
                    "label_mr": "वेळ",
                    "type": "time",
                    "width": "quarter",
                },
                {
                    "name": "appendix_d_sign",
                    "label": "Signature",
                    "label_mr": "स्वाक्षरी",
                    "type": "signature",
                    "width": "quarter",
                },
                {
                    "name": "appendix_d_special_note",
                    "label": "Special note",
                    "label_mr": "विशेष सूचना",
                    "type": "textarea",
                    "rows": 2,
                    "width": "full",
                },
                {
                    "name": "appendix_d_media",
                    "label": "Photographs / recordings",
                    "type": "media",
                    "accept": ["image", "video"],
                    "multiple": True,
                    "help": (
                        "Unlocked once परिशिष्ट ड is signed. Files upload straight to "
                        "secure storage."
                    ),
                },
            ],
        },
    ],
}

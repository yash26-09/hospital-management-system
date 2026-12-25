"""The clinic's 4-page indoor (IPD) admission case paper, as a schema.

Digitises the admission folder the doctor uses for inpatients:

  Page 1 - admission sheet: registration, room/ward/bed, patient and husband
           demographics, billing responsibility, admission/discharge dates, and
           the two printed consents (संमती पत्र and B.T. Consent).
  Page 2 - case sheet: diagnosis, allergies, menstrual and obstetric history,
           high-risk factors, past/personal/family history, investigations,
           general condition and pelvic assessment.
  Page 3 - operation record and labour & delivery record.
  Page 4 - nursing & drug chart.

Opened from the OPD case paper via its `next_forms`.

NOTE ON CONSENT WORDING: the B.T. Consent text is shared with the standalone
B.T. consent (consents.py). The `संमती पत्र` on page 1 is transcribed from an
enlargement of page 3 of "Seva hospital Forms.pdf" and kept as printed, except
one obvious misprint: धारणार->धरणार. Consent text is never invented.
"""

from __future__ import annotations

from typing import Any

# Shared with the standalone B.T. consent so the wording is identical everywhere.
# Re-transcribed from the clearer standalone scan: the copy that used to live
# here had drifted from the print (e.g. "शुश्रुषेसाठी" where the form says "धुळ्याला").
from app.seeds.consents import BT_CONSENT_TEXT

YES_NO = [
    {"value": "yes", "label": "Yes"},
    {"value": "no", "label": "No"},
]


def _checklist(name: str, label: str, options: list[str], **extra: Any) -> dict[str, Any]:
    return {
        "name": name,
        "label": label,
        "type": "checklist",
        "options": [
            {"value": option.lower().replace(" ", "_").replace("/", "_"), "label": option}
            for option in options
        ],
        **extra,
    }


# ---------------------------------------------------------------------------
# Page 1 - admission sheet
# ---------------------------------------------------------------------------

#: The printed संमती पत्र of the admission sheet - a delivery (प्रसुती) consent.
ADMISSION_CONSENT_TEXT = (
    "या हॉस्पिटलच्या डॉक्टरांनी आम्हाला स्पष्ट कल्पना दिली आहे की कुठलीही प्रसुती "
    "संपूर्णपणे सुरक्षित नसते,\n\n"
    "सर्व साधारण निरोगी असणाऱ्या गरोदर महिला स्त्रीला नॉर्मल प्रसुतिच्या वेळी किंवा "
    "सिझरच्या वेळी काही नैसर्गिक आपत्ती येऊ शकतात. जसे - प्रसुती पुर्व अती रक्तस्त्राव "
    "होणे, प्रसुतीनंतर अती रक्तस्त्राव होणे, प्रसुती मार्ग फाटणे रक्तदाब वाढणे किंवा कमी "
    "होणे, झटके येणे, नाळ बाहेर येणे, बाळाने पोटातच संडास करणे, बाळाचे डोके अडकणे, "
    "किंवा खांदा अडकणे, बाळाचे हृदयाचे ठोके कमी होणे, बाळ गुदमरणे, प्रसुतीनंतर लगेचच "
    "बाळ न रडणे, वरील लक्षणे प्रसुतीच्या वेळी नैसर्गिकरित्या आपोआपच होऊ शकतात. अशा "
    "वेळी गरोदर महिला व तिच्या बाळाच्या जीवाना धोका निर्माण होऊ शकतो.\n\n"
    "तरी आम्ही आमच्या पेशंटला स्वत:च्या जबाबदारीवर या हॉस्पिटलमध्ये प्रसुतीसाठी दाखल "
    "करीत आहोत. डॉक्टर व हॉस्पिटलला आम्ही जबाबदार धरणार नाही. वरील लक्षणांवर योग्यवेळी "
    "योग्य तो उपचार करण्यास आमची संमती आहे."
)

PAGE_1_SECTIONS: list[dict[str, Any]] = [
    {
        "id": "admission_header",
        "page": 1,
        "title": "Admission",
        "columns": 4,
        "fields": [
            {
                "name": "registration_status",
                "label": "Registration",
                "type": "radio",
                "width": "half",
                "options": [
                    {"value": "registered", "label": "Registered"},
                    {"value": "unregistered", "label": "Unregistered"},
                ],
            },
            {"name": "room_no", "label": "Room no.", "type": "text", "width": "quarter"},
            {"name": "ward", "label": "Ward", "type": "text", "width": "quarter"},
            {"name": "bed_no", "label": "Bed no.", "type": "text", "width": "quarter"},
            {"name": "bill_no", "label": "Bill no.", "type": "text", "width": "quarter"},
            {"name": "indoor_no", "label": "Indoor no.", "type": "text", "width": "quarter"},
        ],
    },
    {
        "id": "patient_details",
        "page": 1,
        "title": "Patient details",
        "title_mr": "रुग्णाची माहिती",
        "description": "Carried over from the OPD case paper - correct here if the sheet differs.",
        "columns": 3,
        "fields": [
            {"name": "patient_surname", "label": "Surname", "type": "text", "width": "third"},
            {"name": "patient_first_name", "label": "First name", "type": "text", "width": "third"},
            {
                "name": "fathers_husbands_name",
                "label": "Father's / Husband's name",
                "type": "text",
                "width": "third",
            },
            {
                "name": "sex",
                "label": "Sex",
                "type": "radio",
                "width": "quarter",
                "maps_to": "sex",
                "options": [
                    {"value": "female", "label": "F"},
                    {"value": "male", "label": "M"},
                    {"value": "other", "label": "Other"},
                ],
            },
            {
                "name": "age",
                "label": "Age",
                "type": "integer",
                "unit": "years",
                "width": "quarter",
                "min": 0,
                "max": 130,
                "maps_to": "age_years",
            },
            {
                "name": "weight_kg",
                "label": "Wt.",
                "type": "number",
                "unit": "kg",
                "width": "quarter",
                "min": 0,
                "max": 300,
            },
            {"name": "occupation", "label": "Occupation", "type": "text", "width": "quarter"},
            {
                "name": "address",
                "label": "Address",
                "type": "textarea",
                "rows": 2,
                "width": "half",
                "maps_to": "address",
            },
            {"name": "religion", "label": "Religion", "type": "text", "width": "quarter"},
            {"name": "phone_res", "label": "Ph. (Res.)", "type": "text", "width": "quarter"},
            {"name": "phone_office", "label": "Ph. (Office)", "type": "text", "width": "quarter"},
            {
                "name": "mobile",
                "label": "Mobile",
                "type": "text",
                "width": "quarter",
                # Same bound as patients.phone, which this writes through to.
                "max_length": 32,
                "maps_to": "phone",
            },
        ],
    },
    {
        "id": "husband_details",
        "page": 1,
        "title": "Husband's details",
        "columns": 3,
        "fields": [
            {"name": "husband_surname", "label": "Surname", "type": "text", "width": "third"},
            {"name": "husband_first_name", "label": "First name", "type": "text", "width": "third"},
            {
                "name": "husband_middle_name",
                "label": "Middle name",
                "type": "text",
                "width": "third",
            },
            {
                "name": "husband_age",
                "label": "Age",
                "type": "integer",
                "unit": "years",
                "width": "quarter",
                "min": 0,
                "max": 130,
            },
            {"name": "husband_religion", "label": "Religion", "type": "text", "width": "quarter"},
            {"name": "husband_occupation", "label": "Occupation", "type": "text", "width": "half"},
            {
                "name": "husband_address",
                "label": "Address",
                "type": "textarea",
                "rows": 2,
                "width": "half",
            },
            {
                "name": "husband_phone_res",
                "label": "Ph. (Res.)",
                "type": "text",
                "width": "quarter",
            },
            {
                "name": "husband_phone_office",
                "label": "Ph. (Office)",
                "type": "text",
                "width": "quarter",
            },
            {"name": "husband_mobile", "label": "Mobile", "type": "text", "width": "quarter"},
        ],
    },
    {
        "id": "billing",
        "page": 1,
        "title": "Responsible for payment of bills",
        "columns": 1,
        "fields": [
            {
                "name": "payer_name_address",
                "label": "Name & address of person / TPA office",
                "type": "textarea",
                "rows": 3,
            }
        ],
    },
    {
        "id": "admission_dates",
        "page": 1,
        "title": "Admission & discharge",
        "columns": 4,
        "fields": [
            {"name": "doa_date", "label": "D.O.A.", "type": "date", "width": "quarter"},
            {"name": "doa_time", "label": "D.O.A. time", "type": "time", "width": "quarter"},
            {
                "name": "doop_date",
                "label": "D.O.OP. / DELI.",
                "type": "date",
                "width": "quarter",
                "help": "Date of operation or delivery",
            },
            {"name": "doop_time", "label": "D.O.OP. time", "type": "time", "width": "quarter"},
            {"name": "dod_date", "label": "D.O.D.", "type": "date", "width": "quarter"},
            {"name": "dod_time", "label": "D.O.D. time", "type": "time", "width": "quarter"},
            {
                "name": "discharge_type",
                "label": "Outcome",
                "type": "radio",
                "width": "half",
                "options": [
                    {"value": "discharged", "label": "Discharged"},
                    {"value": "transferred", "label": "Transferred"},
                    {"value": "ama", "label": "A.M.A."},
                    {"value": "absconded", "label": "Absconded"},
                    {"value": "expired", "label": "Expired"},
                ],
            },
        ],
    },
    {
        "id": "admission_consent",
        "page": 1,
        "title": "Consent",
        "title_mr": "संमती पत्र",
        "columns": 2,
        "fields": [
            {
                "name": "admission_consent_body",
                "label": "Declaration",
                "type": "consent_text",
                "text": ADMISSION_CONSENT_TEXT,
            },
            {
                "name": "admission_consent_patient_sign",
                "label": "पेशंटची सही / Patient signature",
                "type": "signature",
                "width": "half",
            },
            {
                "name": "admission_consent_relative_sign",
                "label": "नातेवाईकाचे नांव व नाते / Relative name & relation",
                "type": "signature",
                "width": "half",
            },
        ],
    },
    {
        "id": "bt_consent",
        "page": 1,
        "title": "B.T. Consent",
        "title_mr": "रक्त संक्रमण संमती",
        "columns": 2,
        "fields": [
            {
                "name": "bt_consent_body",
                "label": "Declaration",
                "type": "consent_text",
                "text": BT_CONSENT_TEXT,
            },
            {
                "name": "bt_consent_patient_sign",
                "label": "पेशंटची सही / Patient signature",
                "type": "signature",
                "width": "half",
            },
            {
                "name": "bt_consent_relative_sign",
                "label": "नातेवाईकाचे नांव व नाते / Relative name & relation",
                "type": "signature",
                "width": "half",
            },
        ],
    },
]


# ---------------------------------------------------------------------------
# Page 2 - case sheet
# ---------------------------------------------------------------------------

PAGE_2_SECTIONS: list[dict[str, Any]] = [
    {
        "id": "diagnosis",
        "page": 2,
        "title": "Diagnosis",
        "columns": 2,
        "fields": [
            {"name": "ref_doctor", "label": "Ref. doctor", "type": "text", "width": "half"},
            {
                "name": "under_care_of",
                "label": "Under care of Dr.",
                "type": "text",
                "width": "half",
            },
            {
                "name": "final_diagnosis",
                "label": "Final diagnosis",
                "type": "textarea",
                "rows": 2,
                "width": "full",
            },
            {"name": "allergies", "label": "Allergies", "type": "text", "width": "full"},
        ],
    },
    {
        "id": "obstetric_history",
        "page": 2,
        "title": "Menstrual & obstetric history",
        "columns": 4,
        "fields": [
            {"name": "lmp", "label": "L.M.P.", "type": "date", "width": "quarter"},
            {"name": "present_mh", "label": "Present M.H.", "type": "text", "width": "quarter"},
            {"name": "past_mh", "label": "Past M.H.", "type": "text", "width": "quarter"},
            {
                "name": "edd_by_dates",
                "label": "E.D.D. (by dates)",
                "type": "date",
                "width": "quarter",
            },
            {"name": "edd_by_usg", "label": "E.D.D. (by USG)", "type": "date", "width": "quarter"},
            {
                "name": "obstetric_events",
                "label": "Previous deliveries / abortions",
                "type": "table",
                "min_rows": 3,
                "columns": [
                    {
                        "name": "delivery_type",
                        "label": "Type of delivery / abortion",
                        "type": "text",
                    },
                    {"name": "child_sex_age", "label": "Sex & age of child", "type": "text"},
                    {"name": "place", "label": "Place of delivery / abortion", "type": "text"},
                    {"name": "anomalies", "label": "Anomalies / problems if any", "type": "text"},
                ],
            },
        ],
    },
    {
        "id": "risk_and_history",
        "page": 2,
        "title": "Risk factors & history",
        "columns": 1,
        "fields": [
            _checklist(
                "high_risk_factors",
                "High risk factors",
                [
                    "Small/Big baby",
                    "Precious delivery",
                    "Bad obstetric history",
                    "Infertility",
                    "Down syndrome",
                    "Congenital anomalies",
                    "Radiation exposure",
                    "Rh negative",
                    "Any other",
                ],
            ),
            {
                "name": "surgical_history",
                "label": "Surgical history",
                "type": "textarea",
                "rows": 2,
            },
            _checklist(
                "past_history",
                "Past history",
                [
                    "Diabetes",
                    "Hypertension",
                    "Tuberculosis",
                    "Hepatitis",
                    "Asthma",
                    "Thyroid",
                    "Heart disease",
                    "Any other",
                ],
            ),
            _checklist(
                "personal_history",
                "Personal history",
                [
                    "Smoking",
                    "Tobacco",
                    "Alcohol",
                    "Drugs",
                    "Exposure",
                    "Contact lenses",
                    "Any other",
                ],
            ),
            _checklist(
                "family_history",
                "Family history",
                [
                    "Diabetes",
                    "Hypertension",
                    "Heart disease",
                    "Twins",
                    "Congenital",
                    "Asthma",
                    "Tuberculosis",
                    "Any other",
                ],
            ),
            {
                "name": "medical_history_medication",
                "label": "Medical history & present medication (if any)",
                "type": "textarea",
                "rows": 3,
            },
        ],
    },
    {
        "id": "investigations",
        "page": 2,
        "title": "Investigations",
        "columns": 1,
        "fields": [
            {
                "name": "investigations",
                "label": "Investigations",
                "type": "table",
                "min_rows": 2,
                "columns": [
                    {"name": "date", "label": "Date", "type": "date"},
                    {"name": "hb", "label": "Hb", "type": "text"},
                    {"name": "blood_group", "label": "Blood group", "type": "text"},
                    {"name": "bt_ct", "label": "B.T./C.T.", "type": "text"},
                    {"name": "lh", "label": "L.H.", "type": "text"},
                    {"name": "bsl", "label": "B.S.L.", "type": "text"},
                    {"name": "fsh", "label": "FSH", "type": "text"},
                    {"name": "hiv", "label": "HIV", "type": "text"},
                    {"name": "vdrl", "label": "VDRL", "type": "text"},
                    {"name": "prolactin", "label": "Prolactin", "type": "text"},
                    {"name": "ausag", "label": "AusAg", "type": "text"},
                    {"name": "tt", "label": "T/T", "type": "text"},
                    {"name": "tsh", "label": "TSH", "type": "text"},
                    {"name": "urine", "label": "Urine", "type": "text"},
                    {"name": "creatinine_urea", "label": "Creatinine / Urea", "type": "text"},
                ],
            },
            {"name": "usg_reports", "label": "USG reports", "type": "textarea", "rows": 3},
        ],
    },
    {
        "id": "general_condition",
        "page": 2,
        "title": "General condition",
        "columns": 4,
        "fields": [
            {
                "name": "height_cm",
                "label": "Height",
                "type": "number",
                "unit": "cm",
                "width": "quarter",
            },
            {
                "name": "gc_weight_kg",
                "label": "Weight",
                "type": "number",
                "unit": "kg",
                "width": "quarter",
            },
            {
                "name": "gc_bp",
                "label": "B.P.",
                "type": "text",
                "unit": "mm of Hg",
                "width": "quarter",
            },
            {
                "name": "gc_pulse",
                "label": "Pulse",
                "type": "integer",
                "unit": "/min",
                "width": "quarter",
            },
            {
                "name": "gc_resp",
                "label": "Resp.",
                "type": "integer",
                "unit": "/min",
                "width": "quarter",
            },
            {
                "name": "anaemia_pallor",
                "label": "Anaemia / pallor",
                "type": "text",
                "width": "quarter",
            },
            {"name": "oedema", "label": "Oedema", "type": "text", "width": "quarter"},
            {"name": "jaundice", "label": "Jaundice", "type": "text", "width": "quarter"},
            {"name": "gc_rs", "label": "R.S.", "type": "text", "width": "quarter"},
            {"name": "gc_cvs", "label": "C.V.S.", "type": "text", "width": "quarter"},
            {"name": "urine_albumin", "label": "Urine albumin", "type": "text", "width": "quarter"},
            {"name": "pa_lie", "label": "P/A - Lie", "type": "text", "width": "quarter"},
            {
                "name": "pa_presentation",
                "label": "P/A - Presentation",
                "type": "text",
                "width": "quarter",
            },
            {"name": "pa_position", "label": "P/A - Position", "type": "text", "width": "quarter"},
            {"name": "fhs", "label": "F.H.S.", "type": "text", "width": "quarter"},
            {"name": "pa_any_other", "label": "Any other", "type": "text", "width": "quarter"},
            {"name": "pv_exam", "label": "P/V", "type": "text", "width": "half"},
            {
                "name": "pelvic_assessment",
                "label": "Pelvic assessment",
                "type": "textarea",
                "rows": 2,
                "width": "full",
            },
        ],
    },
]


# ---------------------------------------------------------------------------
# Page 3 - operation record + labour & delivery record
# ---------------------------------------------------------------------------

PAGE_3_SECTIONS: list[dict[str, Any]] = [
    {
        "id": "operation_record",
        "page": 3,
        "title": "Operations record",
        "columns": 4,
        "fields": [
            {"name": "surgeon", "label": "Surgeon", "type": "text", "width": "quarter"},
            {"name": "assistant", "label": "Assistant", "type": "text", "width": "quarter"},
            {"name": "op_nurse", "label": "Nurse", "type": "text", "width": "quarter"},
            {"name": "anaesthetist", "label": "Anaesthetist", "type": "text", "width": "quarter"},
            {"name": "op_date", "label": "Date", "type": "date", "width": "quarter"},
            {"name": "op_time_from", "label": "Time from", "type": "time", "width": "quarter"},
            {"name": "op_time_to", "label": "Time to", "type": "time", "width": "quarter"},
            {
                "name": "anaesthesia_type",
                "label": "Anaesthesia type",
                "type": "radio",
                "width": "half",
                "options": [
                    {"value": "ga", "label": "G.A."},
                    {"value": "sa", "label": "S.A."},
                    {"value": "ea", "label": "E.A."},
                    {"value": "la", "label": "L.A."},
                ],
            },
            {
                "name": "operation_type",
                "label": "Operation type",
                "type": "radio",
                "width": "half",
                "options": [
                    {"value": "minor", "label": "Minor"},
                    {"value": "major", "label": "Major"},
                    {"value": "superspeciality", "label": "Superspeciality"},
                ],
            },
            {
                "name": "name_of_procedure",
                "label": "Name of procedure",
                "type": "text",
                "width": "full",
            },
            {
                "name": "operative_notes",
                "label": "Operative notes",
                "type": "textarea",
                "rows": 4,
                "width": "full",
            },
            {
                "name": "material_for_hpe",
                "label": "Material for H.P.E.",
                "type": "radio",
                "width": "quarter",
                "options": YES_NO,
            },
            {
                "name": "hpe_lab",
                "label": "H.P.E. lab",
                "type": "text",
                "width": "quarter",
                "visibleWhen": {"field": "material_for_hpe", "equals": "yes"},
            },
        ],
    },
    {
        "id": "labour_record",
        "page": 3,
        "title": "Labour & delivery record",
        "columns": 4,
        "fields": [
            _checklist(
                "type_of_labour",
                "Type of labour",
                ["Spontaneous", "Induced by stripping", "ARM", "Oxytocic", "Combined"],
                width="full",
            ),
            {"name": "labour_1st_stage", "label": "1st stage", "type": "text", "width": "third"},
            {"name": "labour_2nd_stage", "label": "2nd stage", "type": "text", "width": "third"},
            {"name": "labour_3rd_stage", "label": "3rd stage", "type": "text", "width": "third"},
            {
                "name": "delivery_details",
                "label": "Details of delivery",
                "type": "table",
                "min_rows": 1,
                "columns": [
                    {"name": "date_day", "label": "Date & day", "type": "text"},
                    {"name": "time", "label": "Time", "type": "time"},
                    {"name": "sex", "label": "Sex", "type": "text"},
                    {"name": "weight", "label": "Wt.", "type": "text"},
                    {"name": "apgar", "label": "Apgar", "type": "text"},
                    {"name": "type", "label": "Type", "type": "text"},
                    {"name": "complications", "label": "Complications", "type": "text"},
                    {"name": "baby_blood_group", "label": "Baby's blood group", "type": "text"},
                ],
            },
            {
                "name": "placenta_membranes",
                "label": "Placenta & membranes",
                "type": "radio",
                "width": "half",
                "options": [
                    {"value": "expelled", "label": "Expelled"},
                    {"value": "by_hand", "label": "By hand introduction"},
                    {"value": "cct", "label": "Controlled cord traction"},
                ],
            },
            {
                "name": "condition_of_membranes",
                "label": "Condition of membranes",
                "type": "text",
                "width": "quarter",
            },
            {
                "name": "condition_of_placenta",
                "label": "Condition of placenta",
                "type": "text",
                "width": "quarter",
            },
            {
                "name": "prophylactic_oxytocic",
                "label": "Drugs / prophylactic oxytocic",
                "type": "text",
                "width": "half",
            },
            {
                "name": "pph",
                "label": "P.P.H.",
                "type": "radio",
                "width": "half",
                "options": [
                    {"value": "nil", "label": "Nil"},
                    {"value": "mild", "label": "Mild"},
                    {"value": "moderate", "label": "Moderate"},
                    {"value": "severe", "label": "Severe"},
                ],
            },
            {"name": "conducted_by", "label": "Conducted by", "type": "text", "width": "quarter"},
            {"name": "assisted_by", "label": "Assisted by", "type": "text", "width": "quarter"},
            {
                "name": "anaesthesiologist",
                "label": "Anaesthesiologist",
                "type": "text",
                "width": "quarter",
            },
            {"name": "laceration", "label": "Laceration", "type": "text", "width": "quarter"},
            {
                "name": "episiotomy",
                "label": "Episiotomy",
                "type": "radio",
                "width": "quarter",
                "options": [
                    {"value": "given", "label": "Given"},
                    {"value": "not_given", "label": "Not given"},
                ],
            },
            {
                "name": "labour_analgesia",
                "label": "Labour analgesia",
                "type": "text",
                "width": "quarter",
            },
            {
                "name": "episiotomy_suture_material",
                "label": "Episiotomy suture material",
                "type": "text",
                "width": "half",
            },
        ],
    },
    {
        "id": "post_delivery",
        "page": 3,
        "title": "Maternal condition & post-delivery",
        "columns": 4,
        "fields": [
            {
                "name": "maternal_condition_before_transfer",
                "label": "Maternal condition just before transfer to ward",
                "type": "textarea",
                "rows": 2,
                "width": "full",
            },
            {
                "name": "pd_pulse",
                "label": "Pulse",
                "type": "integer",
                "unit": "/min",
                "width": "quarter",
            },
            {
                "name": "pd_bp",
                "label": "B.P.",
                "type": "text",
                "unit": "mm of Hg",
                "width": "quarter",
            },
            {
                "name": "uterus",
                "label": "Uterus",
                "type": "radio",
                "width": "quarter",
                "options": [
                    {"value": "contracted", "label": "Contracted"},
                    {"value": "flaccid", "label": "Flaccid"},
                ],
            },
            {"name": "bleeding_pv", "label": "Bleeding P/V", "type": "text", "width": "quarter"},
            {
                "name": "post_delivery_orders",
                "label": "Post delivery orders",
                "type": "textarea",
                "rows": 3,
                "width": "full",
            },
            {
                "name": "baby_measurements",
                "label": "Baby",
                "type": "table",
                "min_rows": 1,
                "columns": [
                    {"name": "weight", "label": "Wt.", "type": "text"},
                    {"name": "head_circumference", "label": "H.C.", "type": "text"},
                    {"name": "length", "label": "Length", "type": "text"},
                    {"name": "anomalies", "label": "Anomalies if any", "type": "text"},
                    {"name": "immunization", "label": "Immunization / remark", "type": "text"},
                ],
            },
        ],
    },
]


# ---------------------------------------------------------------------------
# Page 4 - nursing & drug chart
# ---------------------------------------------------------------------------

PAGE_4_SECTIONS: list[dict[str, Any]] = [
    {
        "id": "nursing_chart",
        "page": 4,
        "title": "Nursing chart",
        "description": "One row per observation round. Add rows as the admission continues.",
        "columns": 1,
        "fields": [
            {
                "name": "nursing_observations",
                "label": "Observations",
                "type": "table",
                "min_rows": 4,
                "columns": [
                    {"name": "date", "label": "Date", "type": "date"},
                    {"name": "time", "label": "Time", "type": "time"},
                    {"name": "temp", "label": "Temp", "type": "text"},
                    {"name": "pulse", "label": "Pulse", "type": "text"},
                    {"name": "resp", "label": "Resp.", "type": "text"},
                    {"name": "bp", "label": "B.P.", "type": "text"},
                    {"name": "intake", "label": "Intake", "type": "text"},
                    {"name": "output", "label": "Output", "type": "text"},
                    {"name": "uterine_tone", "label": "Uterine tone", "type": "text"},
                    {"name": "pv_bleeding", "label": "P/V bleeding", "type": "text"},
                    {"name": "remarks", "label": "Remarks / clinical notes", "type": "text"},
                ],
            }
        ],
    },
    {
        "id": "drug_chart",
        "page": 4,
        "title": "Medication",
        "description": (
            "The printed chart has five fixed drug blocks; here the list grows as "
            "needed. Enter the nurse's initials in each time slot given."
        ),
        "columns": 1,
        "fields": [
            {
                "name": "medications",
                "label": "Drug chart",
                "type": "table",
                "min_rows": 5,
                "columns": [
                    {
                        "name": "drug",
                        "label": "Drug",
                        "type": "text",
                        "required": True,
                        # Searchable picker over the clinic's medicine list.
                        "suggest": "medicines",
                    },
                    {"name": "dose", "label": "Dose", "type": "text"},
                    {"name": "route", "label": "Route", "type": "text"},
                    {"name": "start_date", "label": "Date", "type": "date"},
                    {"name": "doctor_sign", "label": "Dr. sign", "type": "text"},
                    {"name": "t0600", "label": "0600", "type": "text"},
                    {"name": "t1000", "label": "1000", "type": "text"},
                    {"name": "t1200", "label": "1200", "type": "text"},
                    {"name": "t1400", "label": "1400", "type": "text"},
                    {"name": "t1800", "label": "1800", "type": "text"},
                    {"name": "t0000", "label": "0000", "type": "text"},
                    {"name": "other_time", "label": "Other time", "type": "text"},
                ],
            }
        ],
    },
]


IPD_CASE_PAPER: dict[str, Any] = {
    "key": "ipd_case_paper",
    "title": "IPD Admission Case Paper",
    "title_mr": "आंतररुग्ण केस पेपर",
    # v2: real admission consent wording; follow-ons point at registered forms.
    "version": 2,
    "category": "ipd",
    "description": (
        "The four-page indoor admission folder: admission sheet and consents, "
        "case sheet, operation & delivery record, nursing & drug chart."
    ),
    # An admitted patient either goes to theatre or goes home; both are
    # offered, neither is assumed.
    "next_forms": [
        {
            "key": "surgery_consent",
            "label": "Patient is going for surgery",
            "label_mr": "रुग्णावर शस्त्रक्रिया करायची आहे",
            "label_hi": "रोगी की शल्यक्रिया होनी है",
            "description": "Opens the surgery & anaesthesia consent (संमती पत्र).",
        },
        {
            "key": "admission_discharge_record",
            "label": "Patient is being discharged",
            "label_mr": "रुग्णाला घरी सोडायचे आहे",
            "label_hi": "रोगी को छुट्टी देनी है",
            "description": "Opens the admission & discharge record and its annexures.",
        },
    ],
    "sections": [
        *PAGE_1_SECTIONS,
        *PAGE_2_SECTIONS,
        *PAGE_3_SECTIONS,
        *PAGE_4_SECTIONS,
    ],
}

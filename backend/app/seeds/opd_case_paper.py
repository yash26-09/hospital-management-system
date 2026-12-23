"""The clinic's OPD case paper, as a schema.

Digitises the two-sheet pad the doctor uses today:

  Page 1 - the printed letterhead sheet: registration header (name, address,
           mobile, Aadhaar), the left examination column, and one Rx table.
  Page 2 - the continuation sheet: the same examination column (no P/V) plus
           two further dated Rx blocks for follow-up visits.

Fields carrying `maps_to` also write the patient record, because the paper form
header IS the registration - staff should never type a name twice.
"""

from __future__ import annotations

from typing import Any

#: The Rx grid is identical on all three prescription blocks, so build it once.
#: Column headings follow the pad: सकाळ / दुपार / संध्या / रात्री / जेवण आधी-नंतर / Qty.
RX_COLUMNS: list[dict[str, Any]] = [
    {
        "name": "medicine",
        "label": "Medicine",
        "type": "text",
        "required": True,
        # Searchable picker over the clinic's medicine list; free text still allowed.
        "suggest": "medicines",
    },
    {"name": "morning", "label": "Morning", "label_mr": "सकाळ", "type": "text"},
    {"name": "afternoon", "label": "Afternoon", "label_mr": "दुपार", "type": "text"},
    {"name": "evening", "label": "Evening", "label_mr": "संध्या", "type": "text"},
    {"name": "night", "label": "Night", "label_mr": "रात्री", "type": "text"},
    {
        "name": "food_timing",
        "label": "Before / after food",
        "label_mr": "जेवण आधी-नंतर",
        "type": "select",
        "options": [
            {"value": "before", "label": "Before food", "label_mr": "जेवणापूर्वी"},
            {"value": "after", "label": "After food", "label_mr": "जेवणानंतर"},
        ],
    },
    {"name": "qty", "label": "Qty", "type": "integer", "min": 0},
]


def _rx_table(name: str, label: str = "Rx") -> dict[str, Any]:
    return {
        "name": name,
        "label": label,
        "type": "table",
        "min_rows": 5,
        "columns": RX_COLUMNS,
    }


def _examination_fields(prefix: str = "", *, include_pv: bool = True) -> list[dict[str, Any]]:
    """The left-hand column of the pad. Page 2 repeats it minus P/V Exam."""
    fields: list[dict[str, Any]] = [
        {
            "name": f"{prefix}chief_complaint",
            "label": "C.O. (complaints of)",
            "type": "textarea",
            "rows": 4,
            "width": "full",
        },
        {
            "name": f"{prefix}pulse",
            "label": "O/E Pulse",
            "type": "integer",
            "unit": "/min",
            "width": "quarter",
            "min": 20,
            "max": 250,
        },
        {
            "name": f"{prefix}temperature_f",
            "label": "Temp",
            "type": "number",
            "unit": "F",
            "width": "quarter",
            "min": 90,
            "max": 110,
        },
        {
            "name": f"{prefix}bp_systolic",
            "label": "B.P. systolic",
            "type": "integer",
            "unit": "mm of Hg",
            "width": "quarter",
            "min": 50,
            "max": 260,
        },
        {
            "name": f"{prefix}bp_diastolic",
            "label": "B.P. diastolic",
            "type": "integer",
            "unit": "mm of Hg",
            "width": "quarter",
            "min": 30,
            "max": 180,
        },
        {
            "name": f"{prefix}spo2",
            "label": "O2 saturation",
            "type": "integer",
            "unit": "%",
            "width": "quarter",
            "min": 40,
            "max": 100,
        },
        {
            "name": f"{prefix}menstrual_history",
            "label": "M.H. (menstrual history)",
            "type": "text",
            "width": "half",
        },
        {"name": f"{prefix}lmp", "label": "LMP", "type": "date", "width": "quarter"},
        {
            "name": f"{prefix}edd",
            "label": "EDD",
            "type": "date",
            "width": "quarter",
            "help": "Expected date of delivery",
        },
        {
            "name": f"{prefix}obstetric_history",
            "label": "O/H. (obstetric history)",
            "type": "text",
            "width": "full",
        },
        # G / P / L / A - gravida, para, living, abortions.
        {
            "name": f"{prefix}gravida",
            "label": "G",
            "type": "integer",
            "width": "quarter",
            "min": 0,
            "max": 20,
        },
        {
            "name": f"{prefix}para",
            "label": "P",
            "type": "integer",
            "width": "quarter",
            "min": 0,
            "max": 20,
        },
        {
            "name": f"{prefix}living",
            "label": "L",
            "type": "integer",
            "width": "quarter",
            "min": 0,
            "max": 20,
        },
        {
            "name": f"{prefix}abortions",
            "label": "A",
            "type": "integer",
            "width": "quarter",
            "min": 0,
            "max": 20,
        },
        {"name": f"{prefix}general_exam", "label": "G.E.", "type": "text", "width": "half"},
        {"name": f"{prefix}respiratory_system", "label": "R.S.", "type": "text", "width": "half"},
        {"name": f"{prefix}cvs", "label": "C.V.S.", "type": "text", "width": "half"},
        {"name": f"{prefix}per_abdomen", "label": "P/A", "type": "text", "width": "half"},
        {"name": f"{prefix}ps_exam", "label": "P/S Exam.", "type": "text", "width": "half"},
    ]
    if include_pv:
        fields.append(
            {"name": f"{prefix}pv_exam", "label": "P/V Exam.", "type": "text", "width": "half"}
        )
    fields.append(
        {
            "name": f"{prefix}patho_usg_xray",
            "label": "Patho. / USG / X-ray",
            "type": "textarea",
            "rows": 2,
            "width": "full",
        }
    )
    return fields


def _dispensing_fields(prefix: str) -> list[dict[str, Any]]:
    """The strip printed under every Rx block on the pad."""
    return [
        {
            "name": f"{prefix}dispensed_by",
            "label": "Dispensed by medical store (name & address)",
            "type": "text",
            "width": "half",
        },
        {
            "name": f"{prefix}dispensed_sign",
            "label": "Dispensing signature",
            "type": "signature",
            "width": "half",
        },
    ]


OPD_CASE_PAPER: dict[str, Any] = {
    "key": "opd_case_paper",
    "title": "OPD Case Paper",
    "title_mr": "बाह्यरुग्ण केस पेपर",
    "version": 1,
    "category": "opd",
    "description": (
        "The clinic's two-sheet OPD pad: registration and first visit on page 1, "
        "follow-up visits on page 2."
    ),
    # What happens after the OPD visit is a clinical decision, so it is offered
    # as a choice. Most patients go home and pick nothing at all.
    "next_forms": [
        {
            "key": "ipd_case_paper",
            "label": "Patient is being admitted",
            "label_mr": "रुग्णाला दाखल करायचे आहे",
            "label_hi": "रोगी को भर्ती करना है",
            "description": "Opens the indoor admission folder.",
        },
        {
            "key": "consultation_record",
            "label": "Patient is going for surgery",
            "label_mr": "रुग्णावर शस्त्रक्रिया करायची आहे",
            "label_hi": "रोगी की शल्यक्रिया होनी है",
            "description": "Opens the surgical consent (संमती पत्र) and consultation folder.",
        },
    ],
    "sections": [
        # ------------------------------------------------------------------
        # Page 1 - registration header + first visit
        # ------------------------------------------------------------------
        {
            "id": "registration",
            "page": 1,
            "title": "Patient details",
            "title_mr": "रुग्णाची माहिती",
            "columns": 4,
            "fields": [
                {
                    "name": "patient_name",
                    "label": "Name",
                    "label_mr": "नांव",
                    "type": "text",
                    "required": True,
                    "width": "half",
                    "maps_to": "full_name",
                },
                {
                    "name": "visit_date",
                    "label": "Date",
                    "label_mr": "दि.",
                    "type": "date",
                    "width": "quarter",
                },
                {
                    "name": "reg_no",
                    "label": "Case paper no.",
                    "label_mr": "No.",
                    "type": "text",
                    "width": "quarter",
                    "max_length": 32,
                    "maps_to": "mrn",
                    "help": "Leave blank to generate one automatically",
                },
                {
                    "name": "age",
                    "label": "Age",
                    "type": "integer",
                    "width": "quarter",
                    "min": 0,
                    "max": 130,
                    "maps_to": "age_years",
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
                    "name": "weight_kg",
                    "label": "Wt.",
                    "type": "number",
                    "unit": "kg",
                    "width": "quarter",
                    "min": 0,
                    "max": 300,
                },
                {
                    "name": "mobile",
                    "label": "Mobile no.",
                    "label_mr": "मोबाईल नं.",
                    "type": "text",
                    "width": "quarter",
                    "max_length": 32,
                    "maps_to": "phone",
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
                    "name": "aadhaar_last4",
                    "label": "Aadhaar - last 4 digits",
                    "label_mr": "आधार नंबर (शेवटचे ४ अंक)",
                    "type": "text",
                    "width": "half",
                    "max_length": 4,
                    "maps_to": "aadhaar_last4",
                    "help": (
                        "Only the last 4 digits are stored. Keeping full Aadhaar numbers "
                        "creates obligations under the Aadhaar Act that this system is not "
                        "built to meet."
                    ),
                },
            ],
        },
        {
            "id": "examination",
            "page": 1,
            "title": "Examination",
            "title_mr": "तपासणी",
            "columns": 2,
            "fields": _examination_fields(),
        },
        {
            "id": "rx",
            "page": 1,
            "title": "Rx",
            "columns": 1,
            "fields": [
                _rx_table("prescription"),
                {"name": "advice", "label": "Advice", "type": "textarea", "rows": 2},
                *_dispensing_fields(""),
            ],
        },
        # ------------------------------------------------------------------
        # Page 2 - continuation sheet
        # ------------------------------------------------------------------
        {
            "id": "followup_examination",
            "page": 2,
            "title": "Follow-up examination",
            "title_mr": "पुढील तपासणी",
            "description": "Continuation sheet - leave blank until the patient returns.",
            "columns": 2,
            "fields": _examination_fields("fu_", include_pv=False),
        },
        {
            "id": "followup_rx_1",
            "page": 2,
            "title": "Follow-up Rx (1)",
            "columns": 1,
            "fields": [
                {
                    "name": "fu1_date",
                    "label": "Date",
                    "label_mr": "दि.",
                    "type": "date",
                    "width": "quarter",
                },
                _rx_table("fu1_prescription"),
                *_dispensing_fields("fu1_"),
            ],
        },
        {
            "id": "followup_rx_2",
            "page": 2,
            "title": "Follow-up Rx (2)",
            "columns": 1,
            "fields": [
                {
                    "name": "fu2_date",
                    "label": "Date",
                    "label_mr": "दि.",
                    "type": "date",
                    "width": "quarter",
                },
                _rx_table("fu2_prescription"),
                *_dispensing_fields("fu2_"),
            ],
        },
    ],
}

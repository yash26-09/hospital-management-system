"""Clinical record sheets - history, examination, investigations, notes, charts.

  first_consultation_report  - page 9
  systemic_review            - page 10
  investigation_sheet        - page 11
  consultant_notes           - page 12 (from the Oct 2024 surgery camp paperwork)
  medication_sheet           - page 16 (from the Oct 2024 surgery camp paperwork)
  daily_round_sheet          - page 18
  advice_treatment_sheet     - page 19

(Pages of "Seva hospital Forms.pdf".) The camp sheets carried SVKM's letterhead;
per the clinic's decision they are general Seva forms and print on Seva's.

None of these writes the patient record (no `maps_to`): the patient's name, age
and sex come from the patient the form is opened for, and print in the PDF
header. Printed spellings on the systemic review (Cynosis, Fatique, Whewzing,
Miagrating...) are corrected in the labels - these are checklist labels, not
legal text.

Grids that the paper prints as fixed columns of dates (the round sheet's four
date columns, the medication sheet's frequency boxes) are tables here: one row
per round or per medicine, and rows can be added past what the paper had room for.
"""

from __future__ import annotations

from typing import Any

from app.seeds._helpers import checklist, diagram, notes, signature, text

BLOOD_GROUPS = [
    {"value": group, "label": group} for group in ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-")
]


def _vital(name: str, label: str, unit: str, lo: float, hi: float, **extra: Any) -> dict[str, Any]:
    return {
        "name": name,
        "label": label,
        "type": "number",
        "unit": unit,
        "min": lo,
        "max": hi,
        "width": "quarter",
        **extra,
    }


# ---------------------------------------------------------------------------
# First consultation report
# ---------------------------------------------------------------------------

FIRST_CONSULTATION_REPORT: dict[str, Any] = {
    "key": "first_consultation_report",
    "title": "First Consultation Report",
    "title_mr": "प्रथम तपासणी अहवाल",
    "version": 2,
    "category": "clinical",
    "description": (
        "Presenting complaints, past history and general examination at first consultation."
    ),
    "sections": [
        {
            "id": "header",
            "columns": 2,
            "fields": [
                text("ip_no", "I.P. no.", width="half", max_length=32),
                {"name": "consultation_date", "label": "Date", "type": "date", "width": "half"},
            ],
        },
        {
            "id": "complaints",
            "title": "Presenting complaints & duration (C/O)",
            "fields": [notes("presenting_complaints", "C/O", rows=5, required=True)],
        },
        {
            "id": "past_history",
            "title": "Past history & duration of any operation / injury / accident",
            "columns": 2,
            "fields": [
                text("ph_diabetes", "1. Diabetes", width="half"),
                text("ph_hypertension", "4. Hypertension", width="half"),
                text("ph_heart_disease", "2. Heart disease", width="half"),
                text("ph_copd", "5. COPD", width="half"),
                text("ph_cancer", "3. Cancer", width="half"),
                text("ph_other", "6. Other", width="half"),
                notes(
                    "ph_operations_injuries",
                    "Operations / injuries / accidents (with duration)",
                    rows=3,
                ),
            ],
        },
        {
            "id": "general_examination",
            "title": "General examination",
            "columns": 4,
            "fields": [
                _vital("pulse", "1. Pulse", "/min", 0, 300),
                _vital("respiration", "2. Respiration", "/min", 0, 100),
                _vital("temperature", "3. Temp.", "°F", 80, 115),
                text("bp", "5. B.P.", unit="mm of Hg", width="quarter", placeholder="120/80"),
                _vital("spo2", "6. SpO2", "%", 0, 100),
                _vital("hgt", "7. HGT", "mg/dL", 0, 1000),
                notes("exam_others", "4. Others", rows=2, width="half"),
            ],
        },
        {
            "id": "sign",
            "columns": 2,
            "fields": [signature("doctor_signature", "Doctor")],
        },
    ],
}


# ---------------------------------------------------------------------------
# Systemic review
# ---------------------------------------------------------------------------


def _system(name: str, label: str, findings: list[str], **extra: Any) -> list[dict[str, Any]]:
    """One printed line of the review: the listed findings to tick, plus the dotted line."""
    return [
        checklist(name, label, findings),
        text(f"{name}_notes", f"{label} - notes", **extra),
    ]


SYSTEMIC_REVIEW: dict[str, Any] = {
    "key": "systemic_review",
    "title": "Systemic Review",
    "title_mr": "संस्थानिहाय तपासणी",
    "version": 4,
    "category": "clinical",
    "description": "Complaints, history and a system-by-system review and examination.",
    "sections": [
        {
            "id": "history",
            "title": "Complaints & history",
            "fields": [
                *_system(
                    "complaints",
                    "C/O",
                    [
                        "Fever",
                        "Headache",
                        "Bodyache",
                        "Fever with rigor",
                        "Chill",
                        "Cramps",
                        "Evening raised fever",
                    ],
                ),
                *_system(
                    "on_examination",
                    "O/E",
                    [
                        "Clubbing",
                        "Cyanosis",
                        "Icterus",
                        "Pallor",
                        "Oedema",
                        "Lymph node",
                        "Injuries",
                        "Peripheral pulsation",
                    ],
                ),
                *_system(
                    "past_history",
                    "P/H",
                    [
                        "Operation",
                        "Illness",
                        "Allergies",
                        "Convulsions",
                        "Rheumatic fever",
                        "Tobacco",
                        "Alcohol",
                        "Smoking",
                        "Drug addiction",
                    ],
                ),
                *_system(
                    "family_history",
                    "F/H",
                    [
                        "Diabetes",
                        "TB",
                        "Hypertension",
                        "Kidney diseases",
                        "Cancer",
                        "AIDS",
                    ],
                ),
            ],
        },
        {
            "id": "systems",
            "title": "Systemic review",
            "fields": [
                {
                    "name": "general_weight",
                    "label": "General - wt.",
                    "type": "number",
                    "unit": "kg",
                    "min": 0,
                    "max": 300,
                    "width": "quarter",
                },
                *_system(
                    "general",
                    "General",
                    [
                        "Recent wt change",
                        "Weakness",
                        "Fatigue",
                        "Vertigo",
                        "Tingling",
                        "Numbness",
                    ],
                ),
                *_system(
                    "skin",
                    "Skin",
                    [
                        "Rash",
                        "Itching",
                        "Dryness",
                        "Lumps",
                        "Boils",
                        "Carbuncles",
                        "Urticaria",
                        "Skin eruption",
                    ],
                ),
                *_system(
                    "eyes",
                    "Eyes",
                    [
                        "Pain",
                        "Redness",
                        "Excessive tearing",
                        "Double vision",
                        "Cataracts",
                        "Glaucoma",
                    ],
                ),
                *_system(
                    "ear_nose",
                    "Ear / Nose",
                    [
                        "Hearing",
                        "Tinnitus",
                        "Vertigo",
                        "Wax",
                        "Discharge",
                        "Earache",
                        "Frequent colds",
                        "Nasal stuffiness",
                        "D.N.S.",
                        "Epistaxis",
                        "Sinus trouble",
                    ],
                ),
                *_system(
                    "mouth_throat",
                    "Mouth / Throat",
                    [
                        "Stomatitis",
                        "Ulcer",
                        "Redness at tonsil / pharynx",
                        "Throat pain",
                        "Stridor",
                        "Dysphonia",
                        "Lump",
                        "Goitre",
                    ],
                ),
                *_system(
                    "breast",
                    "Breast",
                    [
                        "Lumps",
                        "Pain",
                        "Nipple discharge",
                        "Movement",
                        "Axillary lymph node",
                        "Breast lump",
                        "Sign of abscess",
                    ],
                ),
                diagram("respiratory_diagram", "Respiratory system", "respiratory-system.png"),
                *_system(
                    "respiratory",
                    "Respiratory",
                    [
                        "Breathlessness",
                        "Cough",
                        "Sputum",
                        "Haemoptysis",
                        "Wheezing",
                        "Pain in chest",
                        "Intercostal recession",
                        "Use of accessory resp. muscle",
                        "Tracheal position",
                        "Crepts",
                        "Wheeze",
                        "Pleural rub",
                        "Rhonchi",
                        "Wt. loss",
                    ],
                ),
                *_system(
                    "cardiac",
                    "Cardiac",
                    [
                        "Chest pain",
                        "Migrating",
                        "Breathlessness",
                        "Palpitation",
                        "Sweating",
                        "Dyspnoea",
                        "Orthopnoea",
                        "Heart burning",
                        "Paroxysmal nocturnal dyspnoea",
                        "Oedema",
                        "Joint pain",
                        "Coldness of extremities",
                    ],
                ),
                text("cardiac_murmur", "Murmur", width="half"),
                text("cardiac_heart_sound", "Heart sound", width="half"),
                text("cardiac_jvp", "J.V.P.", width="half"),
                text("cardiac_pericardial_rub", "Pericardial rub", width="half"),
            ],
        },
        # Obstetric history sits straight under C.V.S. at the clinic's request;
        # on paper it is the last block of the sheet.
        {
            "id": "obstetric",
            "title": "Obstetric history",
            "columns": 3,
            "fields": [
                {"name": "lmp", "label": "L.M.P.", "type": "date", "width": "third"},
                text("ut_height", "UT ht.", width="third"),
                text("foetal_heart_sound", "Foetal heart sound", width="third"),
                {
                    "name": "edd",
                    "label": "Expected date of delivery",
                    "type": "date",
                    "width": "third",
                },
                {
                    "name": "living_children",
                    "label": "Living child",
                    "type": "integer",
                    "min": 0,
                    "max": 20,
                    "width": "third",
                },
                text("ectopic_still_birth", "Ectopic / still birth", width="third"),
                notes("pv_exam", "P.V. exam", rows=2),
                notes("uterus", "Uterus", rows=3),
            ],
        },
        {
            "id": "systems_continued",
            "title": "Systemic review (continued)",
            "fields": [
                *_system(
                    "gastrointestinal",
                    "Gastrointestinal",
                    [
                        "Dysphagia",
                        "Heart burn",
                        "Indigestion",
                        "Flatulence",
                        "Hiccups",
                        "Vomiting",
                        "Haematemesis",
                        "Constipation",
                        "Diarrhoea - watery",
                        "Diarrhoea - mucous",
                        "Blood stain",
                        "Abd. pain",
                        "Abd. distension",
                        "Wt. loss",
                        "Rectal bleeding",
                        "Melaena",
                    ],
                ),
                *_system(
                    "urinary",
                    "Urinary",
                    [
                        "Frequency of urine",
                        "Polyuria",
                        "Nocturia",
                        "Dysuria",
                        "Haematuria",
                        "Burning before",
                        "Burning during",
                        "Burning after",
                        "With rigor",
                        "With vomiting",
                    ],
                ),
            ],
        },
        {
            "id": "abdomen",
            "title": "Abdomen",
            "columns": 2,
            "fields": [
                diagram("abdomen_diagram", "Abdomen", "abdomen.svg", width="half"),
                notes("abdomen_tenderness", "Tenderness (site / quadrant)", rows=3, width="half"),
                text("abdomen_ascites", "Ascites", width="half"),
                text("abdomen_peristalsis", "Peristalsis", width="half"),
                text("abdomen_spleen", "Spleen", width="half"),
                text("abdomen_liver", "Liver", width="half"),
                text("genitalia_right", "Genitalia - Rt (testis, epididymis, cord)", width="half"),
                text("genitalia_left", "Genitalia - Lt (testis, epididymis, cord)", width="half"),
                text("prostate", "Prostate", width="half"),
                notes("per_rectal", "P/R", rows=2, width="half"),
            ],
        },
        {
            "id": "gynaec",
            "title": "Gynaecological",
            "columns": 3,
            "fields": [
                {"name": "mc_date", "label": "M.C. date", "type": "date", "width": "third"},
                text("amenorrhoea", "Amenorrhoea", width="third"),
                text("dysmenorrhoea", "Dysmenorrhoea", width="third"),
                text("leucorrhoea", "Leucorrhoea", width="half"),
                text("pv_bleeding", "P/V bleeding", width="half"),
                notes("gynaec_notes", "Notes", rows=3),
            ],
        },
    ],
}


# ---------------------------------------------------------------------------
# Investigations
# ---------------------------------------------------------------------------


def _lab(name: str, label: str, unit: str | None = None) -> dict[str, Any]:
    # Text, not number: reports carry values like "<0.5", "Reactive", "1:160".
    field: dict[str, Any] = {"name": name, "label": label, "type": "text", "width": "quarter"}
    if unit:
        field["unit"] = unit
    return field


INVESTIGATION_SHEET: dict[str, Any] = {
    "key": "investigation_sheet",
    "title": "Investigation Sheet",
    "title_mr": "तपासण्या",
    "version": 2,
    "category": "clinical",
    "description": (
        "Haematology, biochemistry and serology results, sample reports and imaging summary."
    ),
    "sections": [
        {
            "id": "header",
            "columns": 4,
            "fields": [
                {"name": "investigation_date", "label": "Date", "type": "date", "width": "quarter"},
            ],
        },
        {
            "id": "haematology",
            "title": "Haematology",
            "columns": 4,
            "fields": [
                _lab("hb", "Hb", "gm%"),
                _lab("bt", "BT", "min"),
                _lab("ct", "CT", "min"),
                _lab("wbc", "WBC", "/cmm"),
                _lab("tlc_l", "TLC - L", "%"),
                _lab("tlc_n", "TLC - N", "%"),
                _lab("tlc_e", "TLC - E", "%"),
                _lab("tlc_m", "TLC - M", "%"),
                _lab("esr", "ESR", "mm/hr"),
                {
                    "name": "blood_group",
                    "label": "Bl. group",
                    "type": "select",
                    "options": BLOOD_GROUPS,
                    "width": "quarter",
                },
                _lab("bsl_random", "BSL - R", "mg/dL"),
                _lab("bsl_fasting", "BSL - Fasting", "mg/dL"),
                _lab("bsl_pp", "BSL - PP", "mg/dL"),
            ],
        },
        {
            "id": "biochemistry",
            "title": "Biochemistry",
            "columns": 4,
            "fields": [
                _lab("sgot", "S.G.O.T."),
                _lab("sgpt", "S.G.P.T."),
                _lab("se_bilirubin", "Se. Bilirubin"),
                _lab("se_alk_phos", "Se. Alk. Phos."),
                _lab("se_calcium", "Se. Ca."),
                _lab("se_phosphorus", "Se. Phos."),
                _lab("se_uric_acid", "Se. Uric acid"),
                _lab("se_creatinine", "Se. Creat."),
                _lab("se_cholesterol", "Se. Chol."),
                _lab("triglycerides", "Trigly."),
                _lab("se_hdl", "Se. HDL chol."),
                _lab("se_ldl", "Se. LDL chol."),
                _lab("bl_urea", "Bl. Urea"),
                _lab("se_protein", "Se. Pro."),
                _lab("se_albumin", "Se. Alb."),
                _lab("se_amylase", "Se. Amy."),
            ],
        },
        {
            "id": "serology",
            "title": "Serology & other tests",
            "columns": 4,
            "fields": [
                _lab("mp", "MP"),
                _lab("widal", "Widal"),
                _lab("ra_factor", "R.A. Factor"),
                _lab("mantoux", "Mantoux test"),
                _lab("aus_antigen", "Aus. Antigen"),
                _lab("hiv", "HIV I & II"),
                _lab("pregnancy_test", "Pregnancy test"),
                _lab("semen", "Semen"),
                _lab("vdrl", "VDRL"),
            ],
        },
        {
            "id": "samples",
            "title": "C.S.F. / Pleural / Ascitic / Histopathological sample / Urine exam.",
            "fields": [notes("sample_reports", "Findings", rows=6)],
        },
        {
            "id": "imaging",
            "title": "E.C.G. / X-ray / Sonography - diagnosis summary",
            "title_mr": "ई.सी.जी./एक्स-रे/सोनोग्राफी निदान संक्षिप्त",
            "description": "कृपया पेशंटने संपूर्ण रिपोर्ट सांभाळावी (the patient keeps the full report).",
            "fields": [notes("imaging_summary", "Summary", rows=6)],
        },
    ],
}


# ---------------------------------------------------------------------------
# Consultant's notes (camp sheet)
# ---------------------------------------------------------------------------

CONSULTANT_NOTES: dict[str, Any] = {
    "key": "consultant_notes",
    "title": "Consultant's Notes",
    "version": 2,
    "category": "clinical",
    "description": "A dated page of consultant's notes. Start a new one for each visit.",
    "sections": [
        {
            "id": "notes",
            "columns": 2,
            "fields": [
                {
                    "name": "notes_date",
                    "label": "Date",
                    "type": "date",
                    "width": "half",
                    "required": True,
                },
                {"name": "notes_time", "label": "Time", "type": "time", "width": "half"},
                notes("consultant_notes", "Consultant's notes", rows=16, required=True),
                signature("consultant_signature", "Consultant"),
            ],
        }
    ],
}


# ---------------------------------------------------------------------------
# Medication sheet (camp sheet)
# ---------------------------------------------------------------------------

MEDICATION_SHEET: dict[str, Any] = {
    "key": "medication_sheet",
    "title": "Medication Sheet",
    "title_mr": "औषधोपचार पत्रक",
    "version": 2,
    "category": "ipd",
    "description": (
        "Medicines with frequency and timings, signed off by consultant, RMO and nurses."
    ),
    "sections": [
        {
            "id": "header",
            "columns": 4,
            "fields": [
                {"name": "sheet_date", "label": "Date", "type": "date", "width": "quarter"},
            ],
        },
        {
            "id": "medications",
            "title": "Medication",
            "fields": [
                {
                    "name": "medications",
                    "label": "Medication",
                    "type": "table",
                    "min_rows": 6,
                    "columns": [
                        {"name": "start_date", "label": "Date", "type": "date"},
                        {
                            "name": "medication",
                            "label": "Medication",
                            "type": "text",
                            "required": True,
                        },
                        {"name": "dose", "label": "Dose", "type": "text"},
                        {"name": "route", "label": "Route", "type": "text"},
                        {
                            "name": "frequency",
                            "label": "Frequency",
                            "type": "text",
                            "placeholder": "e.g. TDS",
                        },
                        {
                            "name": "times",
                            "label": "Times given",
                            "type": "text",
                            "placeholder": "e.g. 08, 14, 20",
                        },
                    ],
                }
            ],
        },
        {
            "id": "sign_off",
            "title": "Sign-off",
            "columns": 3,
            "fields": [
                text("consultant_name", "Consultant", width="third"),
                text("rmo_name", "R.M.O.", width="third"),
                text("nurse_name", "Nurse", width="third"),
                text("shift_1", "Shift I", width="third"),
                text("shift_2", "Shift II", width="third"),
                text("shift_3", "Shift III", width="third"),
            ],
        },
    ],
}


# ---------------------------------------------------------------------------
# Daily round sheet
# ---------------------------------------------------------------------------

DAILY_ROUND_SHEET: dict[str, Any] = {
    "key": "daily_round_sheet",
    "title": "Daily Round Sheet",
    "title_mr": "दैनंदिन राउंड",
    "version": 2,
    "category": "ipd",
    "description": "Morning and evening rounds for an admitted patient, one row per round.",
    "sections": [
        {
            "id": "header",
            "columns": 4,
            "fields": [
                {"name": "admit_date", "label": "Admit date", "type": "date", "width": "quarter"},
            ],
        },
        {
            "id": "rounds",
            "title": "Rounds",
            "fields": [
                {
                    "name": "rounds",
                    "label": "Morning / evening rounds",
                    "type": "table",
                    "min_rows": 2,
                    "columns": [
                        {"name": "date", "label": "Date", "type": "date", "required": True},
                        {
                            "name": "round",
                            "label": "Round",
                            "type": "select",
                            "options": [
                                {"value": "Morning", "label": "Morning"},
                                {"value": "Evening", "label": "Evening"},
                            ],
                        },
                        {"name": "time", "label": "Time", "type": "time"},
                        {"name": "complaints", "label": "C/O", "type": "text"},
                        {"name": "bp", "label": "B.P.", "type": "text"},
                        {"name": "pulse_hr_temp", "label": "Pulse / H.R. / Temp.", "type": "text"},
                        {"name": "systemic_exam", "label": "Sys. exam", "type": "text"},
                        {"name": "urine_output", "label": "Urine output", "type": "text"},
                        {"name": "stool", "label": "Stool", "type": "text"},
                        {"name": "per_abdomen", "label": "P/A", "type": "text"},
                        {"name": "relative_sign", "label": "Pt. relative sign", "type": "text"},
                    ],
                }
            ],
        },
    ],
}


# ---------------------------------------------------------------------------
# Advice & treatment (ADV / Rx) sheet
# ---------------------------------------------------------------------------

ADVICE_TREATMENT_SHEET: dict[str, Any] = {
    "key": "advice_treatment_sheet",
    "title": "Advice & Treatment Sheet",
    "title_mr": "सल्ला व उपचार",
    "version": 2,
    "category": "ipd",
    "description": "A dated page of advice (ADV) and treatment orders (Rx).",
    "sections": [
        {
            "id": "sheet",
            "columns": 2,
            "fields": [
                {
                    "name": "sheet_date",
                    "label": "Date",
                    "type": "date",
                    "width": "half",
                    "required": True,
                },
                notes("advice", "ADV - advice", rows=10),
                {
                    "name": "treatment",
                    "label": "Rx",
                    "type": "table",
                    "min_rows": 5,
                    "columns": [
                        {
                            "name": "medicine",
                            "label": "Medicine / order",
                            "type": "text",
                            "required": True,
                        },
                        {"name": "dose", "label": "Dose", "type": "text"},
                        {"name": "route", "label": "Route", "type": "text"},
                        {"name": "frequency", "label": "Frequency", "type": "text"},
                        {"name": "duration", "label": "Duration", "type": "text"},
                    ],
                },
                signature("doctor_signature", "Doctor"),
            ],
        }
    ],
}

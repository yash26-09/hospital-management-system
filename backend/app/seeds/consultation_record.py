"""Consultation packet: surgical consent, first consultation, systemic review, investigations.

Digitises the four-sheet folder:

  Page 1 - संमती पत्र, the surgical and anaesthesia informed consent: patient and
           guardian blocks, five numbered risk clauses, surgeon and anaesthetist,
           two witnesses and the patient's signature or thumb impression.
  Page 2 - First Consultation Report: presenting complaints, past history and
           general examination.
  Page 3 - Systemic Review: the printed symptom lists, organ system by organ
           system, each with a free-text line for what the checklist cannot say.
  Page 4 - Investigation: the printed lab panel, plus sample and imaging notes.

CONSENT WORDING
---------------
The five clauses of संमती पत्र are transcribed from the printed sheet and carry a
VERIFY marker. Read them against the paper before the form is used with a
patient - a few phrases were indistinct in the photograph. Consent text is never
paraphrased or invented.
"""

from __future__ import annotations

from typing import Any


def _checklist(name: str, label: str, options: list[str], **extra: Any) -> dict[str, Any]:
    """Printed symptom lists render as multi-selects, one option per printed word."""
    return {
        "name": name,
        "label": label,
        "type": "checklist",
        "options": [
            {
                "value": option.lower()
                .replace(" ", "_")
                .replace("/", "_")
                .replace(".", "")
                .replace("-", "_"),
                "label": option,
            }
            for option in options
        ],
        **extra,
    }


def _system(prefix: str, label: str, options: list[str]) -> list[dict[str, Any]]:
    """One organ system: the printed checklist plus a line for anything else."""
    return [
        _checklist(f"{prefix}_findings", label, options),
        {
            "name": f"{prefix}_notes",
            "label": f"{label} - notes",
            "type": "text",
            "width": "full",
        },
    ]


def _lab(name: str, label: str, unit: str | None = None) -> dict[str, Any]:
    """Lab values stay text: the paper takes ranges and qualifiers, not just numbers."""
    field: dict[str, Any] = {"name": name, "label": label, "type": "text", "width": "quarter"}
    if unit:
        field["unit"] = unit
    return field


SEX_OPTIONS = [
    {"value": "male", "label": "M", "label_mr": "पुरुष", "label_hi": "पुरुष"},
    {"value": "female", "label": "F", "label_mr": "स्त्री", "label_hi": "महिला"},
    {"value": "other", "label": "Other"},
]

#: संमती पत्र - transcribed from the printed sheet. VERIFY before go-live.
SURGICAL_CONSENT_TEXT = (
    "१) सदर औषधोपचार / तपासण्या / शस्त्रक्रिया / उपचारपद्धतीची आवश्यकता, न केल्यास "
    "होणारे परिणाम, आणि ऑपरेशनखेरीज अन्य उपचारपद्धतींचे धोके व तोटे हे सर्व मला "
    "डॉक्टरांनी समजावून दिले आहेत.\n\n"
    "२) कोणतेही ऑपरेशन संपूर्णतः सुरक्षित नसते व औषधोपचार / तपासण्या / शस्त्रक्रिया / "
    "उपचारपद्धती व भूल यांमुळे जीवाला धोका व इजा होण्याची शक्यता सर्वसाधारणपणे निरोगी "
    "असणाऱ्या व्यक्तीलासुद्धा असते याची मला स्वच्छ कल्पना दिली गेली आहे. तरीसुद्धा "
    "ऑपरेशन करण्यास मी पूर्ण संमती देत आहे.\n\n"
    "३) जादा रक्तस्राव, जंतुबाधा, हृदय बंद पडणे, फुप्फुसात रक्ताची गुठळी अडकणे व यासारखे "
    "अकल्पित / इतरही काही धोके शस्त्रक्रियेतून वा भूल देण्यातून उद्भवू शकतात याची कल्पना "
    "मला डॉक्टरांनी दिली आहे व त्यास माझी पूर्ण संमती आहे.\n\n"
    "४) औषधोपचार / तपासण्या / शस्त्रक्रिया / उपचारपद्धती करताना डॉक्टरांना काही कारणाने "
    "भूलेचे स्वरूप बदलावे लागले तर, तसेच अत्यावश्यक वाटल्यास एखादा अवयव वा भाग काढून "
    "टाकावा लागल्यास, अशा बदलास माझी संमती गृहीत आहे व तशी मला कल्पना दिली आहे.\n\n"
    "५) वरील ऑपरेशन व संबंधित भूल यांच्यानंतर क्वचित इच्छित फायदा होण्याऐवजी अन्य त्रास "
    "चालू होऊ शकतो. उदा. १) बेशुद्धी २) ओटीपोटात सूज येणे ३) क्वचितप्रसंगी शस्त्रक्रियेनंतर "
    "सुद्धा गर्भपिशवी वाढू लागणे ४) आतील अवयवांना इजा होणे वा छिद्र पडणे ५) इतर.\n\n"
    "वरील सर्व मजकूर मी वाचला आहे / मला वाचून दाखविण्यात आला आहे. मला तो समजला आहे "
    "व त्यास माझी आपखुशीने मान्यता आहे.\n\n"
    "[ VERIFY: transcribed from the photograph - check word for word against the "
    "printed संमती पत्र before use. A few phrases were indistinct. ]"
)


PAGE_1_SECTIONS: list[dict[str, Any]] = [
    {
        "id": "consent_patient",
        "page": 1,
        "title": "पेशंटची माहिती",
        "title_mr": "पेशंटची माहिती",
        "title_hi": "रोगी की जानकारी",
        "columns": 4,
        "fields": [
            {"name": "sc_patient_name", "label": "Name", "type": "text", "width": "half"},
            {
                "name": "sc_patient_sex",
                "label": "Sex",
                "type": "radio",
                "width": "quarter",
                "options": SEX_OPTIONS,
            },
            {
                "name": "sc_patient_age",
                "label": "Age",
                "type": "integer",
                "unit": "years",
                "width": "quarter",
                "min": 0,
                "max": 130,
            },
            {"name": "sc_reg_no", "label": "Registration no.", "type": "text", "width": "quarter"},
            {
                "name": "sc_diagnosis",
                "label": "Diagnosis",
                "label_mr": "रोग निदान",
                "type": "text",
                "width": "half",
            },
            {
                "name": "sc_operation_name",
                "label": "Name of operation",
                "label_mr": "शस्त्रक्रियेचे नांव",
                "type": "text",
                "width": "full",
            },
        ],
    },
    {
        "id": "consent_guardian",
        "page": 1,
        "title": "पालकाची माहिती",
        "title_mr": "पालकाची माहिती (पेशंट अज्ञान असल्यास)",
        "title_hi": "अभिभावक की जानकारी (रोगी नाबालिग होने पर)",
        "description": "Filled when the patient is a minor.",
        "columns": 4,
        "fields": [
            {"name": "sc_guardian_name", "label": "Name", "type": "text", "width": "half"},
            {
                "name": "sc_guardian_sex",
                "label": "Sex",
                "type": "radio",
                "width": "quarter",
                "options": SEX_OPTIONS,
            },
            {
                "name": "sc_guardian_age",
                "label": "Age",
                "type": "integer",
                "unit": "years",
                "width": "quarter",
                "min": 0,
                "max": 130,
            },
            {
                "name": "sc_guardian_reg_no",
                "label": "Registration no.",
                "type": "text",
                "width": "quarter",
            },
            {
                "name": "sc_guardian_diagnosis",
                "label": "Diagnosis",
                "label_mr": "रोग निदान",
                "type": "text",
                "width": "quarter",
            },
            {
                "name": "sc_guardian_relation",
                "label": "Relation to patient",
                "label_mr": "पेशंटशी नाते",
                "type": "text",
                "width": "half",
            },
        ],
    },
    {
        "id": "consent_declaration",
        "page": 1,
        "title": "संमती पत्र",
        "title_mr": "संमती पत्र",
        "title_hi": "सहमति पत्र",
        "columns": 4,
        "fields": [
            {
                "name": "sc_declarant_name",
                "label": "I, the undersigned",
                "label_mr": "मी, खाली सही करणार",
                "type": "text",
                "width": "half",
            },
            {
                "name": "sc_consent_scope",
                "label": "Consent given for",
                "type": "radio",
                "width": "half",
                "options": [
                    {
                        "value": "self",
                        "label": "Myself",
                        "label_mr": "माझे स्वतःवर",
                        "label_hi": "स्वयं पर",
                    },
                    {
                        "value": "patient_above",
                        "label": "The patient named above",
                        "label_mr": "वरील पेशंटवर",
                        "label_hi": "उपरोक्त रोगी पर",
                    },
                ],
            },
            {
                "name": "sc_consent_body",
                "label": "Declaration",
                "type": "consent_text",
                "text": SURGICAL_CONSENT_TEXT,
                "text_mr": SURGICAL_CONSENT_TEXT,
            },
            {
                "name": "sc_explaining_doctor",
                "label": "Explained to me by Dr.",
                "label_mr": "मला समजावून दिले डॉ.",
                "type": "text",
                "width": "half",
            },
            {
                "name": "sc_other_complications",
                "label": "Other possible complications (clause 5)",
                "label_mr": "इतर संभाव्य त्रास (कलम ५)",
                "label_hi": "अन्य संभावित समस्याएँ (खंड ५)",
                "type": "text",
                "width": "half",
            },
            {
                "name": "sc_surgeon",
                "label": "Surgeon",
                "label_mr": "डॉक्टर (सर्जन)",
                "type": "text",
                "width": "half",
            },
            {
                "name": "sc_anaesthetist",
                "label": "Anaesthetist",
                "label_mr": "डॉक्टर (भूलतज्ज्ञ)",
                "type": "text",
                "width": "half",
            },
        ],
    },
    {
        "id": "consent_signatures",
        "page": 1,
        "title": "Signatures",
        "columns": 3,
        "fields": [
            {
                "name": "sc_patient_sign",
                "label": "Patient signature / thumb impression",
                "label_mr": "पेशंटची सही / हाताचा अंगठा",
                "type": "signature",
                "width": "third",
                "required": True,
            },
            {
                "name": "sc_patient_address",
                "label": "Patient address",
                "type": "text",
                "width": "third",
            },
            {
                "name": "sc_patient_sign_date",
                "label": "Date",
                "type": "date",
                "width": "third",
            },
            {
                "name": "sc_witness1_sign",
                "label": "Witness 1",
                "label_mr": "साक्षीदार १",
                "type": "signature",
                "width": "third",
            },
            {
                "name": "sc_witness1_address",
                "label": "Witness 1 address",
                "type": "text",
                "width": "third",
            },
            {
                "name": "sc_witness1_age",
                "label": "Witness 1 age",
                "type": "integer",
                "unit": "years",
                "width": "third",
                "min": 0,
                "max": 130,
            },
            {
                "name": "sc_witness2_sign",
                "label": "Witness 2",
                "label_mr": "साक्षीदार २",
                "type": "signature",
                "width": "third",
            },
            {
                "name": "sc_witness2_address",
                "label": "Witness 2 address",
                "type": "text",
                "width": "third",
            },
            {
                "name": "sc_witness2_age",
                "label": "Witness 2 age",
                "type": "integer",
                "unit": "years",
                "width": "third",
                "min": 0,
                "max": 130,
            },
        ],
    },
]


PAGE_2_SECTIONS: list[dict[str, Any]] = [
    {
        "id": "first_consultation",
        "page": 2,
        "title": "First Consultation Report",
        "columns": 4,
        "fields": [
            {"name": "fcr_name", "label": "Name", "type": "text", "width": "half"},
            {
                "name": "fcr_age",
                "label": "Age",
                "type": "integer",
                "width": "quarter",
                "min": 0,
                "max": 130,
                "maps_to": "age_years",
            },
            {
                "name": "fcr_sex",
                "label": "Sex",
                "type": "radio",
                "width": "quarter",
                "maps_to": "sex",
                "options": SEX_OPTIONS,
            },
            {"name": "fcr_ip_no", "label": "I.P. no.", "type": "text", "width": "quarter"},
            {"name": "fcr_date", "label": "Date", "type": "date", "width": "quarter"},
            {
                "name": "fcr_presenting_complaints",
                "label": "Presenting complaints & duration (C/O)",
                "type": "textarea",
                "rows": 6,
                "width": "full",
            },
        ],
    },
    {
        "id": "fcr_past_history",
        "page": 2,
        "title": "Past history & duration of any operation / injury / accident",
        "columns": 2,
        "fields": [
            {"name": "fcr_diabetes", "label": "Diabetes", "type": "text", "width": "half"},
            {"name": "fcr_hypertension", "label": "Hypertension", "type": "text", "width": "half"},
            {
                "name": "fcr_heart_disease",
                "label": "Heart disease",
                "type": "text",
                "width": "half",
            },
            {"name": "fcr_copd", "label": "COPD", "type": "text", "width": "half"},
            {"name": "fcr_cancer", "label": "Cancer", "type": "text", "width": "half"},
            {"name": "fcr_other_history", "label": "Other", "type": "text", "width": "half"},
        ],
    },
    {
        "id": "fcr_general_examination",
        "page": 2,
        "title": "General examination",
        "columns": 4,
        "fields": [
            {
                "name": "fcr_pulse",
                "label": "Pulse",
                "type": "text",
                "unit": "/min",
                "width": "quarter",
            },
            {
                "name": "fcr_bp",
                "label": "B.P.",
                "type": "text",
                "unit": "mm of Hg",
                "width": "quarter",
            },
            {
                "name": "fcr_respiration",
                "label": "Respiration",
                "type": "text",
                "unit": "/min",
                "width": "quarter",
            },
            {"name": "fcr_spo2", "label": "SPO2", "type": "text", "unit": "%", "width": "quarter"},
            {"name": "fcr_temp", "label": "Temp", "type": "text", "unit": "F", "width": "quarter"},
            {
                "name": "fcr_hgt",
                "label": "HGT",
                "type": "text",
                "width": "quarter",
                "help": "Haemoglucotest - bedside blood glucose",
            },
            {"name": "fcr_ge_others", "label": "Others", "type": "text", "width": "half"},
        ],
    },
]


# ---------------------------------------------------------------------------
# Page 3 - systemic review
# ---------------------------------------------------------------------------

PAGE_3_SECTIONS: list[dict[str, Any]] = [
    {
        "id": "sr_presenting",
        "page": 3,
        "title": "Presenting features",
        "columns": 1,
        "fields": [
            *_system(
                "sr_co",
                "C/O",
                [
                    "Fever",
                    "Headache",
                    "Bodyache",
                    "Fever with rigor",
                    "Chill",
                    "Cramps",
                    "Evening rise of fever",
                ],
            ),
            *_system(
                "sr_oe",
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
                "sr_ph",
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
                "sr_fh",
                "F/H",
                ["Diabetes", "TB", "Hypertension", "Kidney disease", "Cancer", "AIDS"],
            ),
        ],
    },
    {
        "id": "sr_systems",
        "page": 3,
        "title": "Systemic review",
        "columns": 1,
        "fields": [
            {
                "name": "sr_weight",
                "label": "Weight",
                "type": "number",
                "unit": "kg",
                "width": "quarter",
                "min": 0,
                "max": 300,
            },
            *_system(
                "sr_general",
                "General",
                ["Weight change", "Weakness", "Fatigue", "Vertigo", "Tingling", "Numbness"],
            ),
            *_system(
                "sr_skin",
                "Skin",
                [
                    "Rash",
                    "Itching",
                    "Dryness",
                    "Lumps",
                    "Sores",
                    "Boils",
                    "Carbuncles",
                    "Urticaria",
                    "Skin eruption",
                ],
            ),
            *_system(
                "sr_eyes",
                "Eyes",
                [
                    "Pain",
                    "Redness",
                    "Excessive tearing",
                    "Double vision",
                    "Cataract",
                    "Glaucoma",
                ],
            ),
            *_system(
                "sr_ent",
                "Ear / Nose",
                [
                    "Hearing loss",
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
                "sr_mouth",
                "Mouth / Throat",
                [
                    "Stomatitis",
                    "Ulcer",
                    "Redness of tonsil or pharynx",
                    "Throat pain",
                    "Stridor",
                    "Dysphagia",
                    "Dysphonia",
                    "Lump",
                    "Goitre",
                ],
            ),
            *_system(
                "sr_breast",
                "Breast",
                [
                    "Lumps",
                    "Pain",
                    "Nipple discharge",
                    "Restricted movement",
                    "Axillary lymph node",
                    "Sign of abscess",
                ],
            ),
            *_system(
                "sr_respiratory",
                "Respiratory",
                [
                    "Breathlessness",
                    "Cough",
                    "Sputum",
                    "Haemoptysis",
                    "Wheezing",
                    "Pain in chest",
                    "Intercostal recession",
                    "Use of accessory muscles",
                    "Weight loss",
                ],
            ),
            {
                "name": "sr_respiratory_signs",
                "label": "Tracheal position / creps / wheeze / pleural rub / rhonchi",
                "type": "text",
                "width": "full",
            },
            *_system(
                "sr_cardiac",
                "Cardiac",
                [
                    "Chest pain",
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
            {"name": "sr_murmur", "label": "Murmur", "type": "text", "width": "quarter"},
            {"name": "sr_heart_sound", "label": "Heart sound", "type": "text", "width": "quarter"},
            {"name": "sr_jvp", "label": "J.V.P.", "type": "text", "width": "quarter"},
            {
                "name": "sr_pericardial_rub",
                "label": "Pericardial rub",
                "type": "text",
                "width": "quarter",
            },
            *_system(
                "sr_gi",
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
                    "Diarrhoea",
                    "Blood stain",
                    "Abdominal pain",
                    "Abdominal distension",
                    "Rectal bleeding",
                    "Melaena",
                ],
            ),
            *_system(
                "sr_urinary",
                "Urinary",
                [
                    "Increased frequency",
                    "Polyuria",
                    "Nocturia",
                    "Dysuria",
                    "Haematuria",
                    "Burning before micturition",
                    "Burning during micturition",
                    "Burning after micturition",
                    "With rigor",
                    "With vomiting",
                ],
            ),
        ],
    },
    {
        "id": "sr_abdomen",
        "page": 3,
        "title": "Abdomen & genitalia",
        "columns": 4,
        "fields": [
            {"name": "sr_tenderness", "label": "Tenderness", "type": "text", "width": "quarter"},
            {"name": "sr_ascites", "label": "Ascites", "type": "text", "width": "quarter"},
            {"name": "sr_peristalsis", "label": "Peristalsis", "type": "text", "width": "quarter"},
            {"name": "sr_spleen", "label": "Spleen", "type": "text", "width": "quarter"},
            {"name": "sr_liver", "label": "Liver", "type": "text", "width": "quarter"},
            {"name": "sr_genitalia", "label": "Genitalia", "type": "text", "width": "quarter"},
            {"name": "sr_testis", "label": "Testis", "type": "text", "width": "quarter"},
            {"name": "sr_epididymis", "label": "Epididymis", "type": "text", "width": "quarter"},
            {"name": "sr_cord", "label": "Cord", "type": "text", "width": "quarter"},
            {"name": "sr_right", "label": "Right", "type": "text", "width": "quarter"},
            {"name": "sr_left", "label": "Left", "type": "text", "width": "quarter"},
            {"name": "sr_prostate", "label": "Prostate", "type": "text", "width": "quarter"},
            {"name": "sr_pr", "label": "P/R", "type": "text", "width": "quarter"},
            {
                "name": "sr_abdominal_quadrants",
                "label": "Quadrant findings",
                "type": "textarea",
                "rows": 2,
                "width": "full",
                "help": "The four-quadrant grid printed on the sheet.",
            },
        ],
    },
    {
        "id": "sr_gynaec_obstetric",
        "page": 3,
        "title": "Gynaecological & obstetric",
        "columns": 4,
        "fields": [
            {"name": "sr_mc_date", "label": "M.C. date", "type": "date", "width": "quarter"},
            {"name": "sr_amenorrhoea", "label": "Amenorrhoea", "type": "text", "width": "quarter"},
            {
                "name": "sr_dysmenorrhoea",
                "label": "Dysmenorrhoea",
                "type": "text",
                "width": "quarter",
            },
            {"name": "sr_leucorrhoea", "label": "Leucorrhoea", "type": "text", "width": "quarter"},
            {
                "name": "sr_living_child",
                "label": "Living child",
                "type": "text",
                "width": "quarter",
            },
            {
                "name": "sr_foetal_heart_sound",
                "label": "Foetal heart sound",
                "type": "text",
                "width": "quarter",
            },
            {"name": "sr_lmp", "label": "L.M.P.", "type": "date", "width": "quarter"},
            {
                "name": "sr_ectopic_stillbirth",
                "label": "Ectopic / still birth",
                "type": "text",
                "width": "quarter",
            },
            {"name": "sr_pv_exam", "label": "P/V exam", "type": "text", "width": "half"},
            {"name": "sr_uterus", "label": "Uterus", "type": "text", "width": "half"},
        ],
    },
]


# ---------------------------------------------------------------------------
# Page 4 - investigation
# ---------------------------------------------------------------------------

PAGE_4_SECTIONS: list[dict[str, Any]] = [
    {
        "id": "inv_haematology",
        "page": 4,
        "title": "Haematology",
        "columns": 4,
        "fields": [
            _lab("inv_hb", "Hb", "gm%"),
            _lab("inv_bt", "B.T."),
            _lab("inv_ct", "C.T."),
            _lab("inv_wbc", "WBC"),
            _lab("inv_tlc", "TLC"),
            _lab("inv_dlc_l", "DLC - L"),
            _lab("inv_dlc_n", "DLC - N"),
            _lab("inv_dlc_e", "DLC - E"),
            _lab("inv_dlc_m", "DLC - M"),
            _lab("inv_esr", "E.S.R."),
            _lab("inv_blood_group", "Blood group"),
        ],
    },
    {
        "id": "inv_biochemistry",
        "page": 4,
        "title": "Biochemistry",
        "columns": 4,
        "fields": [
            _lab("inv_bsl_r", "B.S.L. - R"),
            _lab("inv_bsl_fasting", "B.S.L. - fasting"),
            _lab("inv_bsl_pp", "B.S.L. - P.P."),
            _lab("inv_sgot", "S.G.O.T."),
            _lab("inv_sgpt", "S.G.P.T."),
            _lab("inv_se_bilirubin", "Se. bilirubin"),
            _lab("inv_se_alk_pho", "Se. alk. pho."),
            _lab("inv_se_ca", "Se. Ca"),
            _lab("inv_se_phos", "Se. phos."),
            _lab("inv_se_uric_acid", "Se. uric acid"),
            _lab("inv_se_creat", "Se. creatinine"),
            _lab("inv_bl_urea", "Bl. urea"),
            _lab("inv_se_chole", "Se. cholesterol"),
            _lab("inv_trigly", "Triglycerides"),
            _lab("inv_se_hdl", "Se. HDL chol."),
            _lab("inv_se_ldl", "Se. LDL chol."),
            _lab("inv_se_pro", "Se. protein"),
            _lab("inv_se_alb", "Se. albumin"),
            _lab("inv_se_amy", "Se. amylase"),
        ],
    },
    {
        "id": "inv_serology",
        "page": 4,
        "title": "Serology & special tests",
        "columns": 4,
        "fields": [
            _lab("inv_mp", "M.P."),
            _lab("inv_widal", "Widal"),
            _lab("inv_ra_factor", "R.A. factor"),
            _lab("inv_mountoux", "Mountoux test"),
            _lab("inv_aus_antigen", "Aus. antigen"),
            _lab("inv_hiv", "HIV I & II"),
            _lab("inv_vdrl", "VDRL"),
            _lab("inv_pregnancy_test", "Pregnancy test"),
            _lab("inv_semen", "Semen"),
        ],
    },
    {
        "id": "inv_samples_imaging",
        "page": 4,
        "title": "Samples & imaging",
        "columns": 1,
        "fields": [
            {
                "name": "inv_sample_exam",
                "label": "C.S.F. / pleural / ascitic / histopathological sample / urine exam.",
                "type": "textarea",
                "rows": 4,
            },
            {
                "name": "inv_ecg_xray_usg",
                "label": "E.C.G. / X-ray / sonography report",
                "label_mr": "ई.सी.जी. / एक्स-रे / सोनोग्राफी अहवाल",
                "label_hi": "ई.सी.जी. / एक्स-रे / सोनोग्राफी रिपोर्ट",
                "type": "textarea",
                "rows": 4,
                "help": "On paper the report is pasted here; attach the scan as media instead.",
            },
        ],
    },
]


CONSULTATION_RECORD: dict[str, Any] = {
    "key": "consultation_record",
    "title": "Consultation Record & Surgical Consent",
    "title_mr": "सल्ला नोंद व शस्त्रक्रिया संमती",
    "title_hi": "परामर्श रिकॉर्ड व शल्यक्रिया सहमति",
    "version": 1,
    "category": "consultation",
    "description": (
        "The four-sheet consultation folder: surgical and anaesthesia consent "
        "(संमती पत्र), first consultation report, systemic review and investigations."
    ),
    # Reached only by choosing "Patient is going for surgery" on the OPD sheet
    # or the admission folder - it is not part of every patient's paperwork.
    "opened_by_choice": True,
    "next_forms": [
        {
            "key": "discharge_summary",
            "label": "Patient is being discharged",
            "label_mr": "रुग्णाला घरी सोडायचे आहे",
            "label_hi": "रोगी को छुट्टी देनी है",
            "description": "Opens the discharge card and its appendices.",
        },
    ],
    "sections": [
        *PAGE_1_SECTIONS,
        *PAGE_2_SECTIONS,
        *PAGE_3_SECTIONS,
        *PAGE_4_SECTIONS,
    ],
}

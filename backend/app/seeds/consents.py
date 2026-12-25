"""Standalone consent forms.

  bt_consent                    - B.T. (blood transfusion) consent, Seva Hospital
  surgery_consent               - संमती पत्र for surgery / MTP and anaesthesia, Seva Hospital
  operation_procedure_consent   - English Operation / Procedure / Anaesthesia consent

TRANSCRIPTION RULES (consent wording is legal text):
- Transcribed from enlarged scans of the printed forms ("Seva hospital Forms.pdf",
  pages 9, 8 and 13). Wording is kept as printed. Only obvious misprints were
  corrected: त्यला->त्याला, होऊ शकत->होऊ शकते, लावल्यार->लावल्यावर, जास्ट->जास्त
  (B.T.), and "here by"->"hereby" (English consent).
- Where the paper has a blank to write in (a doctor's name, the procedure), the
  text keeps the blank `________` and a field below captures the value.
- surgery_consent, clause 5: the words "पण ते टाळण्यासाठी" are partly covered by
  handwriting on the only scan; they are reconstructed from the legible letters
  and the sentence. Check against a clean printed copy before go-live.

`operation_procedure_consent` came from the October 2024 paediatric surgery camp
paperwork (SVKM letterhead). Per the clinic's decision it is a general Seva form;
nothing camp-specific is kept.
"""

from __future__ import annotations

from typing import Any

from app.seeds._helpers import (
    READ_MODE_MR,
    SEX_OPTIONS,
    checklist,
    consent_text,
    notes,
    signature,
    text,
)

#: Shared with the IPD admission folder (ipd_case_paper.py), so the wording a
#: patient signs is identical wherever the B.T. consent appears.
BT_CONSENT_TEXT = (
    "आमच्या पेशंटला दवाखान्यात औषधोपचारासाठी अ‍ॅडमीट केले आहे. तिच्या / त्यांच्या "
    "शरीरात रक्ताचे प्रमाण कमी आहे. म्हणून तिला / त्याला रक्ताची बॅग / प्लेटलेट / "
    "F.F.P. द्यावे लागेल. तसेच रक्त लावल्याने काहीही रिअ‍ॅक्शन होऊ शकते, हृदयाचे ठोके "
    "वाढू शकतात, किडनी फेल्युअर होऊ शकते व रक्त लावल्यावर पेशंटला जास्त रिअ‍ॅक्शन "
    "आल्यास पेशंटला एखाद्या वेळेस बाहेरगावी धुळ्याला अगर इतरत्र घेवू जावे लागेल. या सर्व "
    "धोक्याची सूचना / कल्पना डॉक्टरांनी आम्हाला दिल्या आहेत. तसे पेशंटला काहीही कमी "
    "जास्त झाल्यास त्यास आम्ही स्वतः जबाबदार राहू, डॉक्टर, सिस्टर्स व इतर हॉस्पिटल "
    "कर्मचारी जबाबदार राहणार नाहीत.\n\n"
    "रक्त बाहेरगावाहून हॉस्पिटल पर्यंत येतांना, विशिष्ट परिस्थितीत आणावे लागते. जर अशा "
    "परिस्थितीत न आणल्यास व कमी जास्त झाल्यास त्याच्यामुळे रिअ‍ॅक्शन येऊ शकते व त्यास "
    "डॉ. व हॉस्पिटल जबाबदार राहणार नाही."
)

BT_CONSENT: dict[str, Any] = {
    "key": "bt_consent",
    "title": "B.T. Consent",
    "title_mr": "रक्त संक्रमण संमती पत्र",
    "version": 2,
    "category": "consent",
    "description": (
        "Blood transfusion consent, for when a transfusion is needed outside the "
        "IPD admission folder (which carries the same wording)."
    ),
    "sections": [
        {
            "id": "consent",
            "title": "B.T. Consent",
            "title_mr": "रक्त संक्रमण संमती",
            "columns": 2,
            "fields": [
                checklist(
                    "blood_products",
                    "To be given",
                    ["Blood bag", "Platelets", "F.F.P."],
                    help="The printed form lists all three; tick what is actually planned.",
                ),
                consent_text("bt_consent_body", "Declaration", BT_CONSENT_TEXT),
                signature(
                    "relative_signature",
                    "सही / नातेवाईकाचे नांव - Signature / relative's name",
                    required=True,
                ),
            ],
        }
    ],
}


# ---------------------------------------------------------------------------
# Seva Hospital संमती पत्र - surgery / MTP and anaesthesia
# ---------------------------------------------------------------------------

SURGERY_CONSENT_TEXT = (
    "मी, ________ खालील सही करणार, माझे स्वतःवर / वरील पेशंटवर गर्भपात शस्त्रक्रिया व "
    "भुल इत्यादी करता खालीलपैकी विशेष कारणांसाठी माझे संमती पत्र देत आहे.\n\n"
    "१) सदर औषधोपचार/तपासण्या/शस्त्रक्रिया/उपचारपद्धतीची आवश्यकता, न केल्यास होणारे "
    "परिणाम, आणि ऑपरेशनखेरीज अन्य उपचारामधील धोके व तोटे हे सर्व, मला डॉ. ________ "
    "यांनी समजावून दिले आहेत.\n\n"
    "२) कोणतेही ऑपरेशन संपूर्णतः सुरक्षित नसते व औषधोपचार/तपासण्या/शस्त्रक्रिया/"
    "उपचारपद्धती वा भूलेमुळे जीवाला धोका व इजा होण्याची शक्यता सर्वसाधारणपणे निरोगी "
    "असणाऱ्या व्यक्तीसुद्धा असते याची मला स्वच्छ कल्पना दिली गेली आहे. तरी सुद्धा "
    "ऑपरेशन करण्यास मी पूर्ण संमती देत आहे.\n\n"
    "३) जादा रक्तस्राव, जंतूबाधा, हृदय बंद पडणे व फुफ्फुसात रक्ताची गुठळी अडकणे व "
    "यासारखे अकल्पीत/इतरही काही धोके शस्त्रक्रियेतून वा भूल देण्यातून उद्भवू शकतात "
    "याची कल्पना मला डॉक्टरांनी दिली आहे. व त्यास माझी पूर्ण संमती आहे.\n\n"
    "४) औषधोपचार/तपासण्या/शस्त्रक्रिया/उपचारपद्धती करतांना डॉक्टरांना काही कारणाने या "
    "भुलेचे स्वरुप बदलावे लागले तर, तसेच अत्यावश्यक वाटल्यास एखादा अवयव वा भाग काढून "
    "टाकावा लागल्यास, अशा बदलास माझी संमती गृहीत आहे व तशी मला कल्पना दिली आहे. तरी "
    "सुद्धा हे पत्करुन माझी पूर्ण संमती आहे.\n\n"
    "५) वरील ऑपरेशन व संबंधित भूल यांच्यानंतर क्वचित इच्छित फायदा होण्याऐवजी अन्य त्रास "
    "चालू होऊ शकतो.\n"
    "उदा. १) वंध्यत्व २) ओटीपोटात सूज येणे ३) क्वचितप्रसंगी या शस्त्रक्रियेनंतर सुद्धा "
    "गर्भाची वाढ चालूच राहणे ४) आतील अवयवांना इजा होणे वा छिद्र पडणे. ५) इतर : ________\n"
    "पण ते टाळण्यासाठी व झाल्यास सुधारण्यासाठी आवश्यक ती काळजी डॉक्टर (सर्जन) ________ "
    "व डॉक्टर (भूलतज्ज्ञ) ________ आणि जरुर वाटल्यास त्यांनी सुचविलेले इतर डॉक्टर "
    "घेतील याचा मला विश्वास आहे व संभाव्य धोक्याची मला कल्पना दिली आहे.\n\n"
    "वरील सर्व मजकूर मी वाचला आहे / मला वाचून दाखविण्यात आला आहे. मला तो समजला आहे व "
    "त्यास माझी संपूर्ण मान्यता आहे."
)

SURGERY_CONSENT: dict[str, Any] = {
    "key": "surgery_consent",
    "title": "Surgery & Anaesthesia Consent",
    "title_mr": "शस्त्रक्रिया व भूल संमती पत्र",
    "version": 2,
    "category": "consent",
    "description": (
        "Seva Hospital's printed संमती पत्र for an operation (including MTP) and "
        "anaesthesia, with guardian details for a minor and two witnesses. The "
        "patient's name, age and sex come from the patient record."
    ),
    "sections": [
        {
            "id": "patient_details",
            "title": "Patient details",
            "title_mr": "पेशंटची माहिती",
            "columns": 3,
            "fields": [
                text("reg_no", "रजि नं. / Reg. no.", width="third", max_length=32),
                text("diagnosis", "रोग निदान / Diagnosis", width="third"),
                text(
                    "surgery_name",
                    "शस्त्रक्रियेचे नांव / Name of surgery",
                    width="third",
                    required=True,
                ),
            ],
        },
        {
            "id": "guardian_details",
            "title": "Guardian details (if the patient is a minor)",
            "title_mr": "पालकाची माहिती",
            "columns": 4,
            "fields": [
                text("guardian_name", "नांव / Name", width="half"),
                {
                    "name": "guardian_sex",
                    "label": "लिंग / Sex",
                    "type": "radio",
                    "width": "quarter",
                    "options": SEX_OPTIONS,
                },
                {
                    "name": "guardian_age",
                    "label": "वय / Age",
                    "type": "integer",
                    "unit": "years",
                    "width": "quarter",
                    "min": 0,
                    "max": 130,
                },
                text("guardian_relation", "पेशंटची नाते / Relation to patient", width="half"),
            ],
        },
        {
            "id": "consent",
            "title": "Consent",
            "title_mr": "संमती",
            "columns": 2,
            "fields": [
                text("declarant_name", "मी, (नांव) / I, (name of signatory)", width="half"),
                {
                    "name": "consent_for",
                    "label": "संमती / Consent for",
                    "type": "radio",
                    "width": "half",
                    "options": [
                        {"value": "self", "label": "Myself", "label_mr": "माझे स्वतःवर"},
                        {
                            "value": "patient",
                            "label": "The patient above",
                            "label_mr": "वरील पेशंटवर",
                        },
                    ],
                },
                consent_text("consent_body", "संमती पत्र", SURGERY_CONSENT_TEXT),
                text(
                    "explaining_doctor",
                    "समजावून देणारे डॉक्टर / Doctor who explained (clause 1)",
                    width="half",
                ),
                text("other_risks", "इतर धोके / Other risks (clause 5)", width="half"),
                text("surgeon_name", "डॉक्टर (सर्जन) / Surgeon", width="half"),
                text("anaesthetist_name", "डॉक्टर (भूलतज्ज्ञ) / Anaesthetist", width="half"),
                {
                    "name": "read_mode",
                    "label": "वाचन / Reading",
                    "type": "radio",
                    "options": READ_MODE_MR,
                },
            ],
        },
        {
            "id": "signatures",
            "title": "Signatures",
            "title_mr": "सह्या",
            "columns": 2,
            "fields": [
                signature(
                    "patient_signature",
                    "पेशंटची सही / डाव्या हाताचा अंगठा - Patient signature / left thumb",
                    required=True,
                ),
                notes("patient_address", "पेशंटचा पत्ता / Patient address", rows=2, width="half"),
                signature("witness_1_signature", "साक्षीदार १ / Witness 1"),
                notes(
                    "witness_1_address", "साक्षीदार १ पत्ता / Witness 1 address", rows=2, width="half"
                ),
                {
                    "name": "witness_1_age",
                    "label": "साक्षीदार १ वय / Witness 1 age",
                    "type": "integer",
                    "unit": "years",
                    "width": "half",
                    "min": 0,
                    "max": 130,
                },
                signature("witness_2_signature", "साक्षीदार २ / Witness 2"),
                notes(
                    "witness_2_address", "साक्षीदार २ पत्ता / Witness 2 address", rows=2, width="half"
                ),
                {
                    "name": "witness_2_age",
                    "label": "साक्षीदार २ वय / Witness 2 age",
                    "type": "integer",
                    "unit": "years",
                    "width": "half",
                    "min": 0,
                    "max": 130,
                },
            ],
        },
    ],
}


# ---------------------------------------------------------------------------
# Operation / Procedure / Anaesthesia consent (English)
# ---------------------------------------------------------------------------

OPERATION_CONSENT_TEXT = (
    "I ________ IPD/OPD No. ________ hereby give consent for my own / relative's "
    "________ (name of the operation/procedure).\n\n"
    "Operation / Procedure / Anaesthesia\n"
    "1. The necessity of this Operation/Procedure/Anaesthesia, the ill effects if this "
    "not performed; hazards and complications in the therapeutic modalities other than "
    "operation have been explained to me by Dr. ________.\n"
    "2. I have been explained clearly that my operation/procedure is not totally safe "
    "and that such procedure or anaesthesia can be a risk to life of an otherwise "
    "healthy person also.\n"
    "3. Doctors have explained to me that excessive bleeding, infection, cardiac arrest, "
    "pulmonary embolism, drug reaction, paralysis, brain damage and complication like "
    "these can arise suddenly and unexpectedly while undergoing operation/procedure or "
    "anaesthesia.\n"
    "4. I give consent for any change in the anaesthesia or operative procedure as well "
    "as for removal of any organ as deemed necessary by the Doctor at the time of "
    "operation/procedure.\n"
    "5. I have been made aware that after operation/procedure and anaesthesia, instead "
    "of desired benefit, some complication may arise e.g. ________\n"
    "and I believe that to avoid such complications, if any, appropriate care shall be "
    "taken by Surgeon - Dr. ________ and Anaesthetist - Dr. ________ or any other "
    "doctors/Assistants/trained staff appointed by them.\n\n"
    "I have read the above / the above has been read out to me. I have understood the "
    "aforesaid and I am willingly giving my consent for the same."
)

OPERATION_PROCEDURE_CONSENT: dict[str, Any] = {
    "key": "operation_procedure_consent",
    "title": "Operation / Procedure Consent",
    "title_mr": "ऑपरेशन / प्रक्रिया संमती पत्र",
    "version": 2,
    "category": "consent",
    "description": (
        "English consent for an operation, procedure and anaesthesia, signed by the "
        "patient or a relative, with the surgeon and anaesthetist."
    ),
    "sections": [
        {
            "id": "details",
            "title": "Details",
            "columns": 3,
            "fields": [
                {"name": "consent_date", "label": "Date", "type": "date", "width": "third"},
                text("declarant_name", "I, (name of signatory)", width="third"),
                text("ipd_opd_no", "IPD / OPD no.", width="third", max_length=32),
                {
                    "name": "consent_for",
                    "label": "Consent for",
                    "type": "radio",
                    "width": "third",
                    "options": [
                        {"value": "own", "label": "My own"},
                        {"value": "relative", "label": "My relative's"},
                    ],
                },
                text(
                    "relation",
                    "Relation to patient",
                    width="third",
                    visibleWhen={"field": "consent_for", "equals": "relative"},
                ),
                text(
                    "procedure_name",
                    "Name of the operation / procedure",
                    width="third",
                    required=True,
                ),
            ],
        },
        {
            "id": "consent",
            "title": "Operation / Procedure / Anaesthesia",
            "columns": 2,
            "fields": [
                consent_text("consent_body", "Consent", OPERATION_CONSENT_TEXT),
                text("explaining_doctor", "Explained by Dr. (clause 1)", width="half"),
                text("possible_complications", "Complications e.g. (clause 5)", width="half"),
                {
                    "name": "read_mode",
                    "label": "Reading",
                    "type": "radio",
                    "options": [
                        {"value": "read_self", "label": "I have read the above"},
                        {"value": "read_out", "label": "The above has been read out to me"},
                    ],
                },
            ],
        },
        {
            "id": "signatures",
            "title": "Signatures",
            "columns": 2,
            "fields": [
                signature("surgeon_signature", "Surgeon - Dr."),
                signature("anaesthetist_signature", "Anaesthetist - Dr."),
                # Not required: the form came from a paediatric camp, where a
                # relative signs for a child. The blank-form rule still applies.
                signature("patient_signature", "Patient's name & signature"),
                {
                    "name": "patient_sign_time",
                    "label": "Patient - time",
                    "type": "time",
                    "width": "half",
                },
                signature("relative_signature", "Relative's name & signature"),
                {
                    "name": "relative_sign_time",
                    "label": "Relative - time",
                    "type": "time",
                    "width": "half",
                },
            ],
        },
    ],
}

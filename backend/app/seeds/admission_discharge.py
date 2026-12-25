"""Seva Hospital's Admission & Discharge Record, with its four annexures.

Digitises pages 6-7 of "Seva hospital Forms.pdf" - one printed sheet, two sides:

  Page 1 - the admission/discharge record (dates, next of kin, referral,
           diagnoses, outcome), परिशिष्ट अ (discharge permission) and
           परिशिष्ट ब (consent to pay costs and bills).
  Page 2 - परिशिष्ट क (general consent letter, 10 clauses) and परिशिष्ट ड
           (statement on the seriousness of the patient's condition - filled only
           when needed).

The patient's name, age, sex and address are printed on the paper too; here they
come from the patient record (and print in the PDF header), so they are not
asked again.

Consent wording is transcribed from enlarged scans and kept as printed, except
obvious misprints: तयाच्या->त्याच्या, औशधोपचार->औषधोपचार (क), कबू->कबूल (ब).
The paper has a "सही" line after clauses 3, 4, 5, 7 and 8 of परिशिष्ट क; here
that is one acknowledgement per clause plus the closing signature.
"""

from __future__ import annotations

from typing import Any

from app.seeds._helpers import checklist, consent_text, notes, signature, text

OUTCOME_OPTIONS = [
    {"value": "cured", "label": "Cured", "label_mr": "संपूर्ण बरा झाला"},
    {"value": "relieved", "label": "Relieved", "label_mr": "सुधारणा झाली"},
    {"value": "unrelieved", "label": "Unrelieved", "label_mr": "मुळीच सुधारणा झाली नाही"},
    {"value": "absconded", "label": "Absconded", "label_mr": "पळाला"},
    {"value": "died", "label": "Died", "label_mr": "मृत्यु पावला"},
]

ANNEX_A_TEXT = (
    "मी/आम्ही या रुग्णास दि. ________ ते दि. ________ पर्यंत औषधोपचार करीत आहे/आहोत. "
    "आज रोजी घरी जाण्यास परवानगी देत आहे / आहोत."
)

ANNEX_B_TEXT = (
    "मला /आम्हाला संभाव्य खर्चाची कल्पना देण्यात आली. मी/आम्ही रुग्णालयात येणारा "
    "सर्वसाधारण दैनंदिन खर्च त्याप्रमाणे तपासण्याचा सर्व उपचार व औषधे यासाठी होणारा खर्च "
    "भरण्याचे मी कबूल करतो.\n"
    "मी/आम्ही आवश्यक ती अनामत रक्कम भरण्याचे व साप्ताहिक व अंतीम बिल भरण्याचे "
    "आपखुशीने मान्य करतो."
)

ANNEX_C_TEXT = (
    "१) डॉक्टरांनी मला/आम्हाला माझ्या/आमच्या रुग्णाच्या (रुग्णाचे नांव) ________ "
    "आजाराची व त्याच्या प्रकृतीची आताच्या परिस्थितीची संपूर्ण माहिती व कल्पना दिली आहे.\n"
    "२) मला/आम्हांला डॉक्टरांनी कराव्या लागणाऱ्या तपासण्या, औषधोपचार, त्यांचे परिणाम व "
    "संभाव्य दुष्परिणाम किंवा अकल्पित प्रतिक्रिया व संभाव्य विकृती व विकोप इ. सर्व "
    "बाबींची संपूर्ण व स्पष्ट कल्पना दिली आहे.\n"
    "३) गरज भासल्यास रुग्णाच्या बाबतीत जरुरीप्रमाणे अतिरिक्त विशेष तज्ञांचा सल्ला "
    "घेण्यास माझी/संमती आहे. त्या संबंधीच्या खर्चाची जबाबदारी माझ्यावर/आमच्यावर राहील.\n"
    "४) गरज भासल्यास अ.द.वि. (अतिदक्षता विभाग) मध्ये हलविण्यास माझी/आमची संमती आहे. "
    "अशा निर्णयाचे परिणाम व त्यासाठी करावा लागणारा खर्चाची जबाबदारी मी/आम्ही स्विकारु.\n"
    "५) आवश्यकतेनुसार कराव्या लागणाऱ्या तपासण्या व औषधोपचार यांना माझी/आमची संमती "
    "आहे. त्याचप्रमाणे या तपासण्या/औषधोपचारांमुळे काही दुष्परिणाम होण्याची शक्यता "
    "असल्यास त्याबद्दल मी/आम्ही संबंधीत डॉक्टरांकडून वेळोवेळी माहिती जाणून घेऊ.\n"
    "६) रुग्णालयात वापरण्यात येणारी औषधे, सलाईनच्या बाटल्या, सलाईन सेट इत्यादी वस्तुचे "
    "रुग्णालयात वापरण्यात येणारी औषधे प्रमाणित कंपन्यांची असतात याची मला जाणीव आहे व ती "
    "स्वखर्चाने आणावी लागतील ह्याची मला/आम्हाला कल्पना दिली आहे.\n"
    "७) रुग्ण अथवा रुग्णाच्या नातेवाईकांकडून रुग्णालयातील वस्तुंची मोडतोड झाल्यास त्याची "
    "सर्व जबाबदारी माझ्यावर/आमच्यावर राहील व त्याचा वेगळा आकार मी/आम्ही भरेन/भरु.\n"
    "८) ह्या हॉस्पिटल मध्ये असलेल्या सुविधा मला/आम्हाला माहीत आहेत. काही प्रकारच्या "
    "सुविधा नसल्याची कल्पना मला/आम्हाला डॉक्टरांनी दिलेली आहे.\n"
    "९) रुग्णालयातील नियमांप्रमाणे रुग्णालयाच्या परवानगीधारक व्यक्तीस शस्त्रक्रिया व इतर "
    "योजना माझ्या/रुग्णाच्या शरीराचे काढलेले वा घेतलेले अवयव/स्नायू तपासण्यास व "
    "त्यानंतर व त्यांची योग्य विल्हेवाट आम्ही करु किंवा लावण्यास मी/आम्ही अनुमती देत "
    "आहे/आहोत.\n"
    "१०) वैद्यकिय ज्ञानाच्या अभिवृद्धीसाठी उपचार करताना घेतलेली छायाचित्रे "
    "(Photographs/Transparencies) दृक-श्राव्य फिती (Audio-Visual Tapes) प्रदर्शित अथवा "
    "प्रकाशित करण्यास माझी/आमची अनुमती आहे. मी /आम्ही असे गृहीत धरतो की अशा प्रदर्शनात "
    "अथवा प्रकाशनात माझी/रुग्णाची ओळख दिली जाणार नाही.\n\n"
    "वरील सर्व कलमे मी/आम्ही वाचली आहेत. ती मला /आम्हाला समजली आहेत व मला /आम्हाला "
    "मान्य आहेत व ती माझ्यावर /आमच्यावर बंधनकारक आहेत. तरी मी / आम्ही रुग्णालयाच्या "
    "अधिकाऱ्यांना मला/रुग्णाचे नांव : ________ सेवा हॉस्पिटल या रुग्णालयात दाखल करुन "
    "घेण्याची विनंती करतो."
)

ANNEX_C_READ_TEXT = (
    "वरील अनुमती पत्राची कलमे मला आमच्या मातृभाषेत वाचली/वाचून दाखविण्यात आलेली/आहेत. "
    "ती मला मान्य आहेत. व माझ्यावर बंधनकारक आहे."
)

ANNEX_D_TEXT = (
    "मला/आम्हाला रुग्णाची प्रकृती चिंताजनक असल्याबद्दल डॉक्टरांनी पुर्ण कल्पना दिली "
    "आहे. रुग्णाचे आजार, त्यावर केले जाणारे उपाय आणि त्यांचे संभाव्य परिणाम व इतर धोके "
    "याबद्दल ही स्पष्ट संपूर्ण कल्पना दिली आहे."
)

ANNEX_D_NOTE = (
    "विशेष सुचना : गरज भासल्यास रुग्णाचे प्रकृतीच्या गांभीर्याबद्दलचे निवेदन परिशिष्ट - ड, "
    "पान २ प्रमाणे निवेदन /वेळोवेळी तयार करुन त्यावर संबंधीतांच्या सह्या घेवून निवेदन / "
    "निवेदने या सोबत जोडावे / जोडीवीत."
)

ADMISSION_DISCHARGE_RECORD: dict[str, Any] = {
    "key": "admission_discharge_record",
    "title": "Admission & Discharge Record",
    "title_mr": "दाखल व डिस्चार्ज नोंद",
    "version": 2,
    "category": "ipd",
    "description": (
        "Admission and discharge sheet with annexures अ (discharge permission), "
        "ब (consent to pay costs), क (general consent) and ड (statement on the "
        "seriousness of the patient's condition)."
    ),
    "sections": [
        # ------------------------------------------------------------------
        # Page 1
        # ------------------------------------------------------------------
        {
            "id": "admission",
            "page": 1,
            "title": "Admission & discharge",
            "title_mr": "दाखल व डिस्चार्ज",
            "columns": 4,
            "fields": [
                {
                    "name": "admission_date",
                    "label": "Admission date / दिनांक",
                    "type": "date",
                    "width": "quarter",
                    "required": True,
                },
                {
                    "name": "admission_time",
                    "label": "दाखल केल्याचा वेळ / Hour",
                    "type": "time",
                    "width": "quarter",
                },
                {
                    "name": "discharge_date",
                    "label": "Discharge date / दिनांक",
                    "type": "date",
                    "width": "quarter",
                },
                {
                    "name": "discharge_time",
                    "label": "रुग्णालयातून सोडल्याचा वेळ / Hour",
                    "type": "time",
                    "width": "quarter",
                },
                text("occupation", "Occupation / व्यवसाय", width="half"),
                text("referred_by", "Referred by / कोणी पाठविले", width="half"),
                text("next_of_kin_name", "Next of kin / जवळच्या नातेवाईकाचे नांव", width="half"),
                notes("next_of_kin_address", "Next of kin address / पत्ता", rows=2, width="half"),
                notes("provisional_diagnosis", "Provisional diagnosis", rows=2, width="half"),
                notes("final_diagnosis", "Final diagnosis / निदान", rows=2, width="half"),
                {
                    "name": "outcome",
                    "label": "Outcome / परिणाम",
                    "type": "radio",
                    "options": OUTCOME_OPTIONS,
                },
                signature("record_signature", "सही / Signature"),
            ],
        },
        {
            "id": "annex_a",
            "page": 1,
            "title": "Annexure A - discharge permission",
            "title_mr": "परिशिष्ट अ",
            "columns": 2,
            "fields": [
                {"name": "annex_a_body", "label": "", "type": "static_text", "text": ANNEX_A_TEXT},
                {
                    "name": "treatment_from",
                    "label": "उपचार दि. पासून / Treated from",
                    "type": "date",
                    "width": "half",
                },
                {
                    "name": "treatment_to",
                    "label": "दि. पर्यंत / Treated until",
                    "type": "date",
                    "width": "half",
                },
                notes("annex_a_final_diagnosis", "Final diagnosis", rows=2),
                text("medical_officer", "तज्ञ वैद्यकीय अधिकारी डॉ. / Medical officer", width="half"),
                {"name": "annex_a_time", "label": "वेळ / Time", "type": "time", "width": "half"},
                signature("annex_a_signature", "स्वाक्षरी / Signature"),
            ],
        },
        {
            "id": "annex_b",
            "page": 1,
            "title": "Annexure B - consent to pay costs and bills",
            "title_mr": "परिशिष्ट ब - खर्च व बिले चुकती करण्याची संमती",
            "columns": 2,
            "fields": [
                consent_text("annex_b_body", "संमती", ANNEX_B_TEXT),
                signature("annex_b_signature", "नातेवाईकाची सही/अंगठा - name, relation, date"),
                notes("annex_b_address", "पत्ता / Address", rows=2, width="half"),
                {"name": "annex_b_time", "label": "वेळ / Time", "type": "time", "width": "half"},
            ],
        },
        # ------------------------------------------------------------------
        # Page 2
        # ------------------------------------------------------------------
        {
            "id": "annex_c",
            "page": 2,
            "title": "Annexure C - consent letter",
            "title_mr": "परिशिष्ट क - अनुमती पत्र",
            "columns": 2,
            "fields": [
                consent_text("annex_c_body", "अनुमती पत्र", ANNEX_C_TEXT),
                checklist(
                    "annex_c_clauses_signed",
                    "Clauses acknowledged (signed on paper)",
                    [
                        "Clause 3 - specialist consultation and its cost",
                        "Clause 4 - shifting to ICU and its cost",
                        "Clause 5 - investigations and treatment",
                        "Clause 7 - damage to hospital property",
                        "Clause 8 - facilities available",
                    ],
                    help="On paper each of these clauses carries its own सही line.",
                ),
                signature("annex_c_relative_signature", "नांव, रुग्णाशी नाते, सही"),
                consent_text("annex_c_read_body", "वाचन", ANNEX_C_READ_TEXT),
                signature("annex_c_witness_1", "साक्षीदाराचे नांव व सही / Witness 1"),
                signature("annex_c_witness_2", "साक्षीदाराचे नांव / Witness 2"),
                signature("annex_c_patient_signature", "पेशंटचे नांव व सही/अंगठा"),
            ],
        },
        {
            "id": "annex_d",
            "page": 2,
            "title": "Annexure D - statement on the seriousness of the condition",
            "title_mr": "परिशिष्ट ड - रुग्णाचे प्रकृतीच्या गांभीर्याबद्दलचे निवेदन",
            "description": "Fill only when the patient's condition is serious.",
            "columns": 2,
            "fields": [
                consent_text("annex_d_body", "निवेदन", ANNEX_D_TEXT),
                {
                    "name": "annex_d_decision",
                    "label": "निर्णय / Decision",
                    "type": "radio",
                    "options": [
                        {
                            "value": "continue_here",
                            "label": "१. वरील सर्व गोष्टी समजावून घेतल्यानंतरच, याच "
                            "रुग्णालयात, मी पुढील औषधोपचारांना संमती देत आहे.",
                        },
                        {
                            "value": "transfer_on_advice",
                            "label": "२. रुग्णावरील पुढील उपचाराकरिता डॉक्टरांचे "
                            "सल्ल्यानुसार आमचे रुग्णास आम्ही ________ या रुग्णालयात "
                            "हलवित आहोत.",
                        },
                        {
                            "value": "leave_against_advice",
                            "label": "३. रुग्णावरील पुढील उपचाराकरिता डॉक्टरांच्या "
                            "सल्ल्याविरुद्ध आम्ही स्वतःचे जबाबदारीवर रुग्णास त्या "
                            "रुग्णालयातून बाहेर हलवित आहोत.",
                        },
                    ],
                },
                text(
                    "annex_d_transfer_hospital",
                    "हलविण्याचे रुग्णालय / Hospital the patient is moved to",
                    visibleWhen={"field": "annex_d_decision", "equals": "transfer_on_advice"},
                ),
                signature("annex_d_relative_signature", "नांव, रुग्णाशी नाते, सही, तारीख"),
                notes("annex_d_relative_address", "पत्ता / Address", rows=2, width="half"),
                signature("annex_d_witness_signature", "साक्षीदाराचे नांव, सही, तारीख"),
                notes(
                    "annex_d_witness_address",
                    "साक्षीदाराचा पत्ता / Witness address",
                    rows=2,
                    width="half",
                ),
                {"name": "annex_d_time", "label": "वेळ / Time", "type": "time", "width": "half"},
                {"name": "annex_d_note", "label": "", "type": "static_text", "text": ANNEX_D_NOTE},
            ],
        },
    ],
}

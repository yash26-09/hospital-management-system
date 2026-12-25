"""Theatre paperwork.

  preoperative_checklist  - page 14 (Seva Hospital)
  operation_record        - page 15 (from the Oct 2024 surgery camp paperwork)
  operation_notes         - page 17 (from the Oct 2024 surgery camp paperwork)

(Pages of "Seva hospital Forms.pdf".) The camp sheets carried SVKM's letterhead;
per the clinic's decision they are general Seva forms and print on Seva's.

The pre-op checklist on paper has a Ward Nurse and an OT Nurse signature column
against every row. Here each nurse signs the checklist once, at the end - a
typed signature per row would be 18 identical names. Row 8 is blank on the
printed form and is left out. The handwritten additions on the scanned copy
("Patho/USG/ECG" next to the X-ray row, "Flatus" next to the tubes) are taken in
as part of the item labels, since the clinic evidently uses them.
"""

from __future__ import annotations

from typing import Any

from app.seeds._helpers import YES_NO, checklist, notes, signature, text

PREOPERATIVE_CHECKLIST: dict[str, Any] = {
    "key": "preoperative_checklist",
    "title": "Pre-operative Checklist",
    "title_mr": "शस्त्रक्रियापूर्व तपासणी यादी",
    "version": 2,
    "category": "surgery",
    "description": "Ward-to-theatre checklist, signed by the ward nurse and the OT nurse.",
    "sections": [
        {
            "id": "patient",
            "title": "Patient",
            "columns": 4,
            "fields": [
                {
                    "name": "checklist_date",
                    "label": "दि. / Date",
                    "type": "date",
                    "width": "quarter",
                },
                text("ward", "Ward", width="quarter"),
                text("ip_no", "I/P no.", width="quarter", max_length=32),
                text("diagnosis", "Diagnosis", width="half"),
                text("proposed_surgery", "Proposed surgery", width="half", required=True),
            ],
        },
        {
            "id": "checklist",
            "title": "Checklist",
            "columns": 4,
            "fields": [
                {
                    "name": "nil_by_mouth_since",
                    "label": "1. Nil by mouth - since",
                    "type": "time",
                    "width": "quarter",
                },
                {
                    "name": "bowel_preparation",
                    "label": "3. Bowel preparation - result",
                    "type": "radio",
                    "width": "quarter",
                    "options": [
                        {"value": "good", "label": "Good"},
                        {"value": "poor", "label": "Poor"},
                    ],
                },
                {
                    "name": "premedication_time",
                    "label": "14. Pre-medication given - time",
                    "type": "time",
                    "width": "quarter",
                },
                {
                    "name": "preop_antibiotic_time",
                    "label": "16. Pre-op antibiotic - time",
                    "type": "time",
                    "width": "quarter",
                },
                {
                    "name": "iv_fluid_started_time",
                    "label": "I.V. fluid started - time",
                    "type": "time",
                    "width": "quarter",
                },
                text("iv_fluid", "18. I.V. fluid", width="quarter"),
                text("crowns_caps_noted", "7. Crown / caps noted", width="half"),
                {
                    "name": "checks",
                    "label": "Checks",
                    "type": "yes_no_grid",
                    "options": YES_NO,
                    "grid_rows": [
                        {"name": "skin_preparation", "label": "2. Skin preparation"},
                        {"name": "jewellery_removed", "label": "4. Jewellery removed"},
                        {
                            "name": "sacred_thread_removed",
                            "label": "5. Sacred thread / chain removed",
                        },
                        {"name": "nail_polish_removed", "label": "6. Nail polish removed"},
                        {"name": "denture_removed", "label": "7. Denture removed"},
                        {"name": "prosthesis_removed", "label": "9. Prosthesis, any, removed"},
                        {"name": "allergies_noted", "label": "10. Allergies noted"},
                        {"name": "consent_signed", "label": "11. Consent form signed"},
                        {"name": "name_band_given", "label": "12. Name band given"},
                        {"name": "theatre_gown_given", "label": "13. Theatre gown & cap given"},
                        {"name": "premedication_given", "label": "14. Pre-medication given"},
                        {
                            "name": "drugs_given",
                            "label": "15. Drugs - Inj. Atropine, Inj. Xylocaine AST, Inj. TT",
                        },
                        {"name": "preop_antibiotic_given", "label": "16. Pre-op antibiotic given"},
                        {
                            "name": "patient_file_complete",
                            "label": "17. Patient file incl. X-ray / Patho / USG / ECG",
                        },
                        {"name": "iv_fluid_given", "label": "18. I.V. fluid"},
                    ],
                },
                checklist("tubes", "19. Tubes", ["Catheter", "Ryles tube", "Flatus tube"]),
                notes("checklist_remarks", "Remarks", rows=2),
            ],
        },
        {
            "id": "signatures",
            "title": "Signatures",
            "columns": 2,
            "fields": [
                signature("ward_nurse_signature", "Ward nurse"),
                signature("ot_nurse_signature", "OT nurse"),
            ],
        },
    ],
}

OPERATION_RECORD: dict[str, Any] = {
    "key": "operation_record",
    "title": "Operation Record",
    "title_mr": "शस्त्रक्रिया नोंद",
    "version": 2,
    "category": "surgery",
    "description": (
        "Diagnosis, operating time, tourniquet, skin preparation, approach and procedure."
    ),
    "sections": [
        {
            "id": "operation",
            "columns": 4,
            "fields": [
                text("procedure", "Procedure", width="half", required=True),
                {"name": "operation_date", "label": "Date", "type": "date", "width": "quarter"},
                notes("diagnosis", "Diagnosis", rows=2),
                {
                    "name": "operating_from",
                    "label": "Operating time - from",
                    "type": "time",
                    "width": "quarter",
                },
                {
                    "name": "operating_to",
                    "label": "Operating time - to",
                    "type": "time",
                    "width": "quarter",
                },
                {
                    "name": "tourniquet_from",
                    "label": "Tourniquet - from",
                    "type": "time",
                    "width": "quarter",
                },
                {
                    "name": "tourniquet_to",
                    "label": "Tourniquet - to",
                    "type": "time",
                    "width": "quarter",
                },
                text("skin_preparation", "Skin preparation", width="half"),
                text("approach", "Approach", width="half"),
                notes("procedure_notes", "Procedure (detail)", rows=14),
                signature("surgeon_signature", "Surgeon - Dr."),
            ],
        }
    ],
}

OPERATION_NOTES: dict[str, Any] = {
    "key": "operation_notes",
    "title": "Operation Notes",
    "title_mr": "शस्त्रक्रिया टिपणी",
    "version": 2,
    "category": "surgery",
    "description": "Procedure notes, specimen sent to pathology, and the theatre team.",
    "sections": [
        {
            "id": "notes",
            "columns": 2,
            "fields": [
                text("procedure", "Procedure", width="half", required=True),
                {"name": "notes_date", "label": "Date", "type": "date", "width": "half"},
                notes("procedure_notes", "Notes", rows=14),
                text("specimen", "Specimen", width="half"),
                text("forwarded_to_pathologist", "Forwarded to pathologist", width="half"),
            ],
        },
        {
            "id": "team",
            "title": "Theatre team",
            "columns": 2,
            "fields": [
                signature("surgeon_signature", "Surgeon - Dr."),
                signature("associate_surgeon_signature", "Associate surgeon - Dr."),
                signature("anaesthetist_signature", "Anaesthetist - Dr."),
                {
                    "name": "anaesthesia_procedure",
                    "label": "Anaesthesia procedure",
                    "type": "radio",
                    "width": "half",
                    "options": [
                        {"value": "ga", "label": "GA"},
                        {"value": "sa", "label": "SA"},
                        {"value": "la", "label": "LA"},
                        {"value": "epidural", "label": "Epidural"},
                    ],
                },
            ],
        },
    ],
}

"""Small builders shared by the seeded form definitions.

They only produce plain dicts in the shape `form_engine.FormDefinition`
validates - nothing here is engine logic. They exist so a 30-option checklist
is one line, not 90.
"""

from __future__ import annotations

import re
from typing import Any

YES_NO: list[dict[str, str]] = [
    {"value": "yes", "label": "Yes"},
    {"value": "no", "label": "No"},
]

#: "I read it myself" vs "it was read out to me" - every consent on paper has
#: this either/or, because many signatories cannot read.
READ_MODE_MR = [
    {"value": "read_self", "label": "I read it myself", "label_mr": "मी स्वतः वाचला"},
    {"value": "read_out", "label": "It was read out to me", "label_mr": "मला वाचून दाखविण्यात आला"},
]

SEX_OPTIONS = [
    {"value": "male", "label": "Male", "label_mr": "पुरुष"},
    {"value": "female", "label": "Female", "label_mr": "स्त्री"},
]


def slug(label: str) -> str:
    """Option value from a printed label: `Fever C Rigor` -> `fever_c_rigor`."""
    value = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")
    if not value or not value[0].isalpha():
        value = f"o_{value}"
    return value


def options(*labels: str) -> list[dict[str, str]]:
    values = [slug(label) for label in labels]
    duplicates = {v for v in values if values.count(v) > 1}
    if duplicates:
        raise ValueError(f"option labels collide after slugging: {sorted(duplicates)}")
    return [{"value": value, "label": label} for value, label in zip(values, labels, strict=True)]


def checklist(name: str, label: str, labels: list[str], **extra: Any) -> dict[str, Any]:
    return {"name": name, "label": label, "type": "checklist", "options": options(*labels), **extra}


def text(name: str, label: str, **extra: Any) -> dict[str, Any]:
    return {"name": name, "label": label, "type": "text", **extra}


def notes(name: str, label: str, rows: int = 3, **extra: Any) -> dict[str, Any]:
    return {"name": name, "label": label, "type": "textarea", "rows": rows, **extra}


def signature(name: str, label: str, **extra: Any) -> dict[str, Any]:
    return {"name": name, "label": label, "type": "signature", "width": "half", **extra}


def consent_text(name: str, label: str, body: str) -> dict[str, Any]:
    """Legal wording, shown read-only and printed verbatim on the PDF."""
    return {"name": name, "label": label, "type": "consent_text", "text": body}


def diagram(name: str, label: str, image: str, **extra: Any) -> dict[str, Any]:
    """A reference picture. `image` is a file in frontend/public/diagrams/."""
    return {"name": name, "label": label, "type": "diagram", "image": image, **extra}

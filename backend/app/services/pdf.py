"""Filled form -> printable PDF, via Jinja2 + WeasyPrint.

The same generic approach as the renderer: one template walks the schema, so a
new form needs no new template. WeasyPrint is sync and CPU-bound, so the render
runs in a worker thread.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from anyio import to_thread
from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.models import FormInstance, FormSchema, Patient
from app.services.form_engine import FormField, parse_definition

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"

_env = Environment(
    loader=FileSystemLoader(TEMPLATE_DIR),
    autoescape=select_autoescape(["html", "xml"]),
    trim_blocks=True,
    lstrip_blocks=True,
)


def _display_value(field: FormField, value: Any) -> Any:
    """Turn a stored answer into something printable."""
    if value is None or value == "" or value == []:
        return ""
    if field.type == "checkbox":
        return "Yes" if value else "No"
    if field.type in {"select", "radio"}:
        for option in field.options or []:
            if option.value == str(value):
                return option.label
        return value
    if field.type == "checklist":
        labels = {o.value: o.label for o in field.options or []}
        return ", ".join(labels.get(str(v), str(v)) for v in value)
    if field.type == "signature":
        parts = [value.get("name"), value.get("relation"), value.get("date")]
        return " / ".join(p for p in parts if p)
    if field.type == "media":
        return f"{len(value)} file(s) attached"
    return value


def build_render_context(
    instance: FormInstance, schema: FormSchema, patient: Patient
) -> dict[str, Any]:
    definition = parse_definition(schema.definition)
    sections = []
    previous_page = None
    for section in definition.sections:
        rendered_fields = []
        for field in section.fields:
            rendered_fields.append(
                {
                    "field": field,
                    "value": instance.data.get(field.name),
                    "display": _display_value(field, instance.data.get(field.name)),
                }
            )
        sections.append(
            {
                "section": section,
                "fields": rendered_fields,
                # Each printed sheet of the pad starts on its own PDF page.
                "starts_page": previous_page is not None and section.page != previous_page,
            }
        )
        previous_page = section.page

    return {
        "title": definition.title,
        "title_mr": definition.title_mr,
        "sections": sections,
        "patient": patient,
        "instance": instance,
        "hospital": {
            "name": "Seva Hospital",
            "name_mr": "सेवा हॉस्पिटल",
            "address": "Shri Samarth, Main Road, Shirpur, Dist. Dhule - 425405",
            "reg_no": "Hosp. Reg. No. GHD/BNH/02/2023",
            "phone": "(02563) 256365",
        },
    }


async def render_form_instance(
    instance: FormInstance, schema: FormSchema, patient: Patient
) -> bytes:
    context = build_render_context(instance, schema, patient)
    html = _env.get_template("form_instance.html").render(**context)

    def _render() -> bytes:
        from weasyprint import HTML  # imported lazily - pulls in native libs

        return HTML(string=html, base_url=str(TEMPLATE_DIR)).write_pdf()

    return await to_thread.run_sync(_render)

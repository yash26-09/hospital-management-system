"""Filled form -> printable PDF, via Jinja2 + WeasyPrint.

The same generic approach as the renderer: one template walks the schema, so a
new form needs no new template. WeasyPrint is sync and CPU-bound, so the render
runs in a worker thread.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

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


#: Print language. English unless the caller asks otherwise.
Language = Literal["en", "mr", "hi"]


def _label(item: Any, lang: Language) -> str:
    """Resolve a label for the print language, falling back to English.

    Falling back rather than blanking is deliberate: clinical abbreviations are
    never translated, so a partly translated form still prints in full.
    """
    english = getattr(item, "label", "") or ""
    if lang == "mr":
        return getattr(item, "label_mr", None) or english
    if lang == "hi":
        return getattr(item, "label_hi", None) or english
    return english


def _title(item: Any, lang: Language) -> str:
    english = getattr(item, "title", "") or ""
    if lang == "mr":
        return getattr(item, "title_mr", None) or english
    if lang == "hi":
        return getattr(item, "title_hi", None) or english
    return english


def _consent_text(field: FormField, lang: Language) -> str:
    """Consent bodies are never machine-translated - only what the clinic entered."""
    english = field.text or ""
    if lang == "mr":
        return field.text_mr or english
    if lang == "hi":
        return field.text_hi or english
    return english


def _display_value(field: FormField, value: Any, lang: Language = "en") -> Any:
    """Turn a stored answer into something printable."""
    if value is None or value == "" or value == []:
        return ""
    if field.type == "checkbox":
        return "Yes" if value else "No"
    if field.type in {"select", "radio"}:
        for option in field.options or []:
            if option.value == str(value):
                return _label(option, lang)
        return value
    if field.type == "checklist":
        labels = {o.value: _label(o, lang) for o in field.options or []}
        return ", ".join(labels.get(str(v), str(v)) for v in value)
    if field.type == "signature":
        parts = [value.get("name"), value.get("relation"), value.get("date")]
        return " / ".join(p for p in parts if p)
    if field.type == "media":
        return f"{len(value)} file(s) attached"
    return value


def build_render_context(
    instance: FormInstance, schema: FormSchema, patient: Patient, lang: Language = "en"
) -> dict[str, Any]:
    definition = parse_definition(schema.definition)
    sections = []
    previous_page = None
    for section in definition.sections:
        rendered_fields = []
        for field in section.fields:
            value = instance.data.get(field.name)
            rendered_fields.append(
                {
                    "field": field,
                    "value": value,
                    "display": _display_value(field, value, lang),
                    # Labels are resolved here rather than in the template, so
                    # the template never has to know a language exists.
                    "label": _label(field, lang),
                    "text": _consent_text(field, lang),
                    "columns": [
                        {"column": column, "label": _label(column, lang)}
                        for column in field.columns or []
                    ],
                    "grid_rows": [
                        {"row": row, "label": _label(row, lang)} for row in field.grid_rows or []
                    ],
                }
            )
        sections.append(
            {
                "section": section,
                "title": _title(section, lang),
                "fields": rendered_fields,
                # Each printed sheet of the pad starts on its own PDF page.
                "starts_page": previous_page is not None and section.page != previous_page,
            }
        )
        previous_page = section.page

    return {
        "lang": lang,
        "title": _title(definition, lang),
        "title_en": definition.title,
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


class PdfEngineUnavailable(RuntimeError):
    """WeasyPrint is installed but its native libraries are not.

    On Windows those (pango, cairo, gdk-pixbuf) come from the GTK3 runtime and
    are not present by default, so the import raises OSError deep inside the
    library. Catching it here turns an unreadable stack trace into an
    instruction.
    """


async def render_form_instance(
    instance: FormInstance, schema: FormSchema, patient: Patient, lang: Language = "en"
) -> bytes:
    context = build_render_context(instance, schema, patient, lang)
    html = _env.get_template("form_instance.html").render(**context)

    def _render() -> bytes:
        try:
            from weasyprint import HTML  # imported lazily - pulls in native libs
        except OSError as exc:  # pragma: no cover - depends on the host
            raise PdfEngineUnavailable(
                "PDF generation needs WeasyPrint's native libraries (pango, cairo, "
                "gdk-pixbuf). On Windows install the GTK3 runtime: "
                "https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer"
                " - then restart the API. Everything else works without it."
            ) from exc

        return HTML(string=html, base_url=str(TEMPLATE_DIR)).write_pdf()

    return await to_thread.run_sync(_render)

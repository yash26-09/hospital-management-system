/**
 * Frontend mirror of `backend/app/services/form_engine.py`.
 *
 * These two files are the contract for the whole form engine. If you add a field
 * type here, add it there (and to the renderer + the PDF template) - nothing else
 * needs to change to support a new form.
 */

export const FIELD_TYPES = [
  "text",
  "textarea",
  "number",
  "integer",
  "date",
  "time",
  "datetime",
  "select",
  "radio",
  "checkbox",
  "checklist",
  "yes_no_grid",
  "table",
  "signature",
  "media",
  "consent_text",
  "static_text",
  "diagram",
  "divider",
] as const;

export type FieldType = (typeof FIELD_TYPES)[number];

export type FieldWidth = "full" | "half" | "third" | "quarter";

export interface FieldOption {
  value: string;
  label: string;
  label_mr?: string | null;
  label_hi?: string | null;
}

export interface GridRow {
  name: string;
  label: string;
  label_mr?: string | null;
  label_hi?: string | null;
}

export interface VisibleWhen {
  field: string;
  equals?: unknown;
  in?: unknown[];
  truthy?: boolean;
}

export interface FormField {
  name: string;
  label: string;
  label_mr?: string | null;
  label_hi?: string | null;
  type: FieldType;
  required?: boolean;
  placeholder?: string | null;
  help?: string | null;
  unit?: string | null;
  default?: unknown;
  width?: FieldWidth;

  min?: number | null;
  max?: number | null;
  max_length?: number | null;
  rows?: number | null;

  options?: FieldOption[] | null;
  /** table only */
  columns?: FormField[] | null;
  /** yes_no_grid only */
  grid_rows?: GridRow[] | null;
  min_rows?: number;
  max_rows?: number | null;

  text?: string | null;
  text_mr?: string | null;
  text_hi?: string | null;

  /** diagram only: a file in public/diagrams/. */
  image?: string | null;

  accept?: Array<"image" | "video" | "document" | "audio"> | null;
  multiple?: boolean;

  /** Also writes this answer onto the patient record (see PATIENT_WRITABLE_FIELDS). */
  maps_to?: string | null;

  /**
   * Text fields / table columns only: suggest entries from a clinic list while
   * typing. The answer stays free text - a pick just fills the box.
   */
  suggest?: "medicines" | null;

  visibleWhen?: VisibleWhen | null;
}

export interface FormSection {
  id: string;
  title?: string | null;
  title_mr?: string | null;
  title_hi?: string | null;
  description?: string | null;
  columns?: 1 | 2 | 3 | 4;
  /** Which printed sheet this section belongs to. >1 page turns on the wizard. */
  page?: number;
  fields: FormField[];
  visibleWhen?: VisibleWhen | null;
}

/** One branch offered after a form is submitted - a decision, not a filename. */
export interface NextForm {
  key: string;
  label: string;
  label_mr?: string | null;
  label_hi?: string | null;
  description?: string | null;
}

export interface FormDefinition {
  key: string;
  title: string;
  title_mr?: string | null;
  title_hi?: string | null;
  version: number;
  category: string;
  description?: string | null;
  unlocks_media?: boolean;
  /** Shorthand for a single unconditional follow-on; folded into `next_forms`. */
  next_form_key?: string | null;
  /** Branches offered on submit. Nothing opens until one is chosen. */
  next_forms?: NextForm[];
  /** Hidden from the form picker; reached only by choosing a branch. */
  opened_by_choice?: boolean;
  sections: FormSection[];
}

/** Field types that render but hold no answer. */
export const PRESENTATIONAL_TYPES: ReadonlySet<FieldType> = new Set([
  "static_text",
  "divider",
  "consent_text",
  "diagram",
]);

/** A signature answer. `image_key` is reserved for drawn signatures (not in the MVP). */
export interface SignatureValue {
  name?: string;
  relation?: string;
  date?: string;
  image_key?: string;
}

export type TableValue = Array<Record<string, unknown>>;
export type YesNoGridValue = Record<string, string>;
export type FormData = Record<string, unknown>;

export function isVisible(condition: VisibleWhen | null | undefined, data: FormData): boolean {
  if (!condition) return true;
  const other = data[condition.field];
  if (condition.truthy !== undefined) return Boolean(other) === condition.truthy;
  if (condition.in !== undefined) return condition.in.includes(other);
  return other === condition.equals;
}

export function defaultValueFor(field: FormField): unknown {
  if (field.default !== undefined && field.default !== null) return field.default;
  switch (field.type) {
    case "checkbox":
      return false;
    case "checklist":
    case "media":
      return [];
    case "table":
      return Array.from({ length: Math.max(field.min_rows ?? 1, 1) }, () => emptyRow(field));
    case "yes_no_grid":
      return {};
    case "signature":
      return { name: "", relation: "", date: "" };
    default:
      return "";
  }
}

export function emptyRow(field: FormField): Record<string, unknown> {
  return Object.fromEntries((field.columns ?? []).map((column) => [column.name, ""]));
}

/** Build the initial RHF defaultValues for a whole form, merged over any saved data. */
export function buildDefaultValues(definition: FormDefinition, saved: FormData = {}): FormData {
  const values: FormData = {};
  for (const section of definition.sections) {
    for (const field of section.fields) {
      if (PRESENTATIONAL_TYPES.has(field.type)) continue;
      const savedValue = saved[field.name];
      values[field.name] =
        savedValue === undefined || savedValue === null ? defaultValueFor(field) : savedValue;
    }
  }
  return values;
}

/**
 * Sections lay out on a 12-column grid that collapses to one column on phones,
 * so a field width maps to a span rather than a fixed pixel size.
 */
export const WIDTH_CLASS: Record<FieldWidth, string> = {
  full: "col-span-1 sm:col-span-12",
  half: "col-span-1 sm:col-span-6",
  third: "col-span-1 sm:col-span-4",
  quarter: "col-span-1 sm:col-span-6 lg:col-span-3",
};

/** `section.columns` only sets the default width for fields that don't specify one. */
export function defaultWidthFor(section: FormSection): FieldWidth {
  switch (section.columns ?? 1) {
    case 4:
      return "quarter";
    case 3:
      return "third";
    case 2:
      return "half";
    default:
      return "full";
  }
}

// --- pages ------------------------------------------------------------------

export function pagesOf(definition: FormDefinition): number[] {
  const pages = new Set(definition.sections.map((section) => section.page ?? 1));
  return [...pages].sort((a, b) => a - b);
}

export function sectionsForPage(definition: FormDefinition, page: number): FormSection[] {
  return definition.sections.filter((section) => (section.page ?? 1) === page);
}

/** Answer-bearing field names on one page - what a wizard step validates. */
export function fieldNamesForPage(definition: FormDefinition, page: number): string[] {
  return sectionsForPage(definition, page)
    .flatMap((section) => section.fields)
    .filter((field) => !PRESENTATIONAL_TYPES.has(field.type))
    .map((field) => field.name);
}

/** Every signature field on the form, in order. */
export function signatureFields(definition: FormDefinition): FormField[] {
  return definition.sections.flatMap((section) =>
    section.fields.filter((field) => field.type === "signature"),
  );
}

/**
 * Mirror of `consent_signed` in the backend engine - keep them identical, or the
 * upload button unlocks on a condition the API then refuses.
 *
 * Every required signature needs a signatory name; if all are optional, one is
 * enough; a form with no signature field cannot be "unsigned".
 *
 * `names` holds the signatory name typed into each field of `signatureFields`,
 * in the same order.
 */
export function isConsentSigned(fields: FormField[], names: unknown[]): boolean {
  if (!fields.length) return true;
  const signed = (index: number) => {
    const value = names[index];
    return typeof value === "string" && value.trim().length > 0;
  };
  const required = fields.map((field, index) => ({ field, index })).filter((e) => e.field.required);
  if (required.length) return required.every((entry) => signed(entry.index));
  return fields.some((_, index) => signed(index));
}

/** Fields that write the patient record, as `{field name: patient column}`. */
export function patientFieldMap(definition: FormDefinition): Record<string, string> {
  const out: Record<string, string> = {};
  for (const section of definition.sections) {
    for (const field of section.fields) {
      if (field.maps_to) out[field.name] = field.maps_to;
    }
  }
  return out;
}

// --- language ---------------------------------------------------------------

export const FORM_LANGUAGES = [
  { value: "en", label: "English", short: "EN" },
  { value: "mr", label: "मराठी", short: "मर" },
  { value: "hi", label: "हिंदी", short: "हि" },
] as const;

export type FormLanguage = (typeof FORM_LANGUAGES)[number]["value"];

export const DEFAULT_FORM_LANGUAGE: FormLanguage = "en";

/** Anything carrying an English label plus optional translations. */
interface Translatable {
  label: string;
  label_mr?: string | null;
  label_hi?: string | null;
}

/**
 * Resolve a label for the chosen language, falling back to English.
 *
 * Falling back rather than showing a blank is deliberate: clinical
 * abbreviations (B.P., L.M.P., C.V.S.) are intentionally never translated, and
 * a half-translated form should still be completely readable.
 */
export function labelOf(item: Translatable, lang: FormLanguage): string {
  if (lang === "mr") return item.label_mr || item.label;
  if (lang === "hi") return item.label_hi || item.label;
  return item.label;
}

/** Section and form titles, which use `title` instead of `label`. */
export function titleOf(
  item: { title?: string | null; title_mr?: string | null; title_hi?: string | null },
  lang: FormLanguage,
): string {
  const english = item.title ?? "";
  if (lang === "mr") return item.title_mr || english;
  if (lang === "hi") return item.title_hi || english;
  return english;
}

/**
 * Consent and undertaking bodies.
 *
 * These are never machine-translated - they are legal wording a patient signs
 * against, so only a translation the clinic actually entered is shown. When one
 * does not exist the printed original stands, whatever language it is in.
 */
export function consentTextOf(field: FormField, lang: FormLanguage): string {
  const english = field.text ?? "";
  if (lang === "mr") return field.text_mr || english;
  if (lang === "hi") return field.text_hi || english;
  return english;
}

/** True when the body shown is not in the language the user asked for. */
export function consentTextIsUntranslated(field: FormField, lang: FormLanguage): boolean {
  if (lang === "en") return false;
  return !(lang === "mr" ? field.text_mr : field.text_hi);
}

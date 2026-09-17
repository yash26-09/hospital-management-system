/**
 * Build a Zod schema from a form definition at runtime.
 *
 * This is the client-side half of the validation contract; the authoritative
 * check is `validate_form_data` in the backend engine. Both read the same
 * definition, so neither needs per-form code.
 */

import type { FieldErrors, Resolver } from "react-hook-form";
import { z } from "zod";

import {
  isVisible,
  PRESENTATIONAL_TYPES,
  type FormData,
  type FormDefinition,
  type FormField,
} from "@/types/form-schema";

const blank = (value: unknown) =>
  value === "" || value === null || value === undefined || (Array.isArray(value) && !value.length);

/** Empty string in, `undefined` out - so optional numeric inputs do not fail coercion. */
const emptyToUndefined = (value: unknown) => (value === "" || value === null ? undefined : value);

function scalarSchema(field: FormField): z.ZodTypeAny {
  switch (field.type) {
    case "number":
    case "integer": {
      let numeric = field.type === "integer" ? z.coerce.number().int() : z.coerce.number();
      if (field.min !== null && field.min !== undefined) numeric = numeric.min(field.min);
      if (field.max !== null && field.max !== undefined) numeric = numeric.max(field.max);
      return z.preprocess(emptyToUndefined, field.required ? numeric : numeric.optional());
    }

    case "date":
    case "datetime":
    case "time":
      return field.required ? z.string().min(1, `${field.label} is required`) : z.string().optional();

    case "checkbox":
      return z.coerce.boolean();

    case "select":
    case "radio": {
      const values = (field.options ?? []).map((option) => option.value);
      const base = values.length ? z.enum(values as [string, ...string[]]) : z.string();
      return field.required ? base : z.union([base, z.literal("")]).optional();
    }

    case "checklist": {
      const values = (field.options ?? []).map((option) => option.value);
      const base = z.array(values.length ? z.enum(values as [string, ...string[]]) : z.string());
      return field.required ? base.min(1, `Select at least one ${field.label}`) : base.optional();
    }

    case "signature": {
      const base = z.object({
        name: z.string().optional(),
        relation: z.string().optional(),
        date: z.string().optional(),
        image_key: z.string().optional(),
      });
      return field.required
        ? base.refine((value) => Boolean(value.name?.trim()), {
            message: `${field.label} needs a signatory name`,
            path: ["name"],
          })
        : base.optional();
    }

    case "media": {
      const base = z.array(z.string());
      return field.required ? base.min(1, `${field.label} needs at least one file`) : base.optional();
    }

    default: {
      let text = z.string();
      if (field.max_length) text = text.max(field.max_length);
      return field.required ? text.min(1, `${field.label} is required`) : text.optional();
    }
  }
}

function tableSchema(field: FormField): z.ZodTypeAny {
  const shape: Record<string, z.ZodTypeAny> = {};
  for (const column of field.columns ?? []) {
    // A row is only validated if the user actually typed in it, so required
    // columns are optional here and enforced by the row-level refinement below.
    shape[column.name] = scalarSchema({ ...column, required: false });
  }

  const row = z.object(shape).superRefine((value, ctx) => {
    const touched = Object.values(value).some((cell) => !blank(cell));
    if (!touched) return;
    for (const column of field.columns ?? []) {
      if (column.required && blank(value[column.name])) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          message: `${column.label} is required`,
          path: [column.name],
        });
      }
    }
  });

  let rows = z.array(row);
  if (field.max_rows) rows = rows.max(field.max_rows);
  if (field.required) {
    return rows.refine(
      (value) => value.some((entry) => Object.values(entry).some((cell) => !blank(cell))),
      { message: `${field.label} needs at least one row` },
    );
  }
  return rows;
}

function yesNoGridSchema(field: FormField): z.ZodTypeAny {
  const values = (field.options ?? []).map((option) => option.value);
  const allowed = values.length ? values : ["yes", "no", "na"];
  const shape = Object.fromEntries(
    (field.grid_rows ?? []).map((row) => [
      row.name,
      z.union([z.enum(allowed as [string, ...string[]]), z.literal("")]).optional(),
    ]),
  );
  const base = z.object(shape);
  return field.required
    ? base.refine((value) => (field.grid_rows ?? []).every((row) => !blank(value[row.name])), {
        message: `Answer every row of ${field.label}`,
      })
    : base.partial();
}

function fieldSchema(field: FormField): z.ZodTypeAny {
  if (field.type === "table") return tableSchema(field);
  if (field.type === "yes_no_grid") return yesNoGridSchema(field);
  return scalarSchema(field);
}

interface BuildOptions {
  /** Drafts save incomplete work, so every field becomes optional. */
  draft?: boolean;
  /**
   * Current answers. A field hidden by its own (or its section's) `visibleWhen`
   * must not be required, so required-ness is resolved against live values.
   */
  values?: FormData;
}

export function buildZodSchema(
  definition: FormDefinition,
  { draft = false, values = {} }: BuildOptions = {},
): z.ZodTypeAny {
  const shape: Record<string, z.ZodTypeAny> = {};

  for (const section of definition.sections) {
    const sectionVisible = isVisible(section.visibleWhen, values);
    for (const field of section.fields) {
      if (PRESENTATIONAL_TYPES.has(field.type)) continue;
      const visible = sectionVisible && isVisible(field.visibleWhen, values);
      const effective = draft || !visible ? { ...field, required: false } : field;
      shape[field.name] = fieldSchema(effective);
    }
  }

  // `passthrough` keeps keys the schema does not know about (older saved data)
  // rather than silently dropping them before the server sees them.
  return z.object(shape).passthrough();
}

/**
 * React Hook Form resolver that rebuilds the schema against the current values,
 * so conditional fields are validated exactly when they are on screen.
 */
export function makeFormResolver(definition: FormDefinition, draft = false): Resolver<FormData> {
  return async (values) => {
    const schema = buildZodSchema(definition, { draft, values });
    const result = schema.safeParse(values);

    if (result.success) return { values: result.data as FormData, errors: {} };

    const errors: Record<string, unknown> = {};
    for (const issue of result.error.issues) {
      // Nest by path so RHF can attach errors to `prescription.0.medicine`.
      let cursor = errors;
      issue.path.slice(0, -1).forEach((segment) => {
        cursor[segment] ??= {};
        cursor = cursor[segment] as Record<string, unknown>;
      });
      const leaf = issue.path.at(-1) ?? "root";
      cursor[leaf] ??= { type: issue.code, message: issue.message };
    }

    return { values: {}, errors: errors as FieldErrors<FormData> };
  };
}

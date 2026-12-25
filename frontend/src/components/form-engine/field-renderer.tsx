"use client";

/**
 * Maps one schema field type to one input. This switch is the ONLY place that
 * knows about field types on the frontend - adding a type means one case here,
 * one case in the backend engine, and one case in the PDF template.
 */

import * as React from "react";
import { useFormContext, useWatch } from "react-hook-form";

import { ChecklistField } from "@/components/form-engine/fields/checklist-field";
import { DiagramField } from "@/components/form-engine/fields/diagram-field";
import { MediaField } from "@/components/form-engine/fields/media-field";
import { MedicinePicker } from "@/components/form-engine/fields/medicine-picker";
import { SignatureField } from "@/components/form-engine/fields/signature-field";
import { TableField } from "@/components/form-engine/fields/table-field";
import { YesNoGridField } from "@/components/form-engine/fields/yes-no-grid-field";
import { FieldShell, useFieldError } from "@/components/form-engine/field-shell";
import { useFormLanguage } from "@/components/form-engine/language";
import { Input, Select, Textarea } from "@/components/ui/input";
import { cn } from "@/lib/utils";
import {
  consentTextIsUntranslated,
  consentTextOf,
  defaultWidthFor,
  labelOf,
  isVisible,
  WIDTH_CLASS,
  type FieldWidth,
  type FormField,
  type FormSection,
} from "@/types/form-schema";

const HTML_INPUT_TYPE: Partial<Record<FormField["type"], string>> = {
  text: "text",
  number: "number",
  integer: "number",
  date: "date",
  time: "time",
  datetime: "datetime-local",
};

function ScalarInput({ field }: { field: FormField }) {
  const { register } = useFormContext();
  const invalid = Boolean(useFieldError(field.name));
  const { lang } = useFormLanguage();

  if (field.suggest === "medicines") {
    return <MedicinePicker name={field.name} invalid={invalid} />;
  }

  if (field.type === "textarea") {
    return (
      <Textarea
        id={field.name}
        rows={field.rows ?? 3}
        placeholder={field.placeholder ?? undefined}
        aria-invalid={invalid}
        {...register(field.name)}
      />
    );
  }

  if (field.type === "select") {
    return (
      <Select id={field.name} aria-invalid={invalid} {...register(field.name)}>
        <option value="">--</option>
        {(field.options ?? []).map((option) => (
          <option key={option.value} value={option.value}>
            {labelOf(option, lang)}
          </option>
        ))}
      </Select>
    );
  }

  if (field.type === "radio") {
    return (
      <div className="flex flex-wrap gap-x-5 gap-y-2 pt-1">
        {(field.options ?? []).map((option) => (
          <label key={option.value} className="flex items-center gap-2 text-sm">
            <input
              type="radio"
              value={option.value}
              className="size-4 accent-[var(--primary)]"
              {...register(field.name)}
            />
            {labelOf(option, lang)}
          </label>
        ))}
      </div>
    );
  }

  return (
    <Input
      id={field.name}
      type={HTML_INPUT_TYPE[field.type] ?? "text"}
      inputMode={field.type === "integer" ? "numeric" : undefined}
      step={field.type === "integer" ? 1 : field.type === "number" ? "any" : undefined}
      min={field.min ?? undefined}
      max={field.max ?? undefined}
      maxLength={field.max_length ?? undefined}
      placeholder={field.placeholder ?? undefined}
      aria-invalid={invalid}
      {...register(field.name)}
    />
  );
}

function CheckboxField({ field, width }: { field: FormField; width: FieldWidth }) {
  const { register } = useFormContext();
  const { lang } = useFormLanguage();
  return (
    <div className={cn(WIDTH_CLASS[width], "flex items-start gap-2.5 pt-5")}>
      <input
        id={field.name}
        type="checkbox"
        className="mt-0.5 size-4 accent-[var(--primary)]"
        {...register(field.name)}
      />
      <label htmlFor={field.name} className="text-sm leading-tight">
        {labelOf(field, lang)}
        {field.help && <span className="block text-xs text-muted-foreground">{field.help}</span>}
      </label>
    </div>
  );
}

/**
 * Consent and undertaking bodies.
 *
 * Never machine-translated: this is wording a patient signs against, so only a
 * translation the clinic actually entered is shown. When one is missing the
 * printed original stands and a note says so, rather than silently showing
 * different words than the language selector implies.
 */
function ConsentText({ field, width }: { field: FormField; width: FieldWidth }) {
  const { lang } = useFormLanguage();
  const body = consentTextOf(field, lang);
  const untranslated = consentTextIsUntranslated(field, lang);

  return (
    <div className={cn(WIDTH_CLASS[width], "space-y-1.5")}>
      {field.label && (
        <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
          {labelOf(field, lang)}
        </p>
      )}
      <div className="max-h-72 overflow-y-auto rounded-md border bg-muted/40 p-3 text-sm leading-relaxed whitespace-pre-wrap">
        {body}
      </div>
      {untranslated && (
        <p className="text-xs text-muted-foreground">
          Shown in its printed language — consent wording is never auto-translated.
        </p>
      )}
    </div>
  );
}

/** Subscribes to one field so a conditional input does not re-render its neighbours. */
function ConditionalField({ field, section }: { field: FormField; section: FormSection }) {
  const watched = useWatch({ name: field.visibleWhen!.field });
  if (!isVisible(field.visibleWhen, { [field.visibleWhen!.field]: watched })) return null;
  return <FieldBody field={field} section={section} />;
}

function FieldBody({ field, section }: { field: FormField; section: FormSection }) {
  const width = field.width ?? defaultWidthFor(section);

  switch (field.type) {
    case "divider":
      return <hr className={cn(WIDTH_CLASS.full, "my-1 border-dashed")} />;

    case "static_text":
    case "consent_text":
      return <ConsentText field={field} width="full" />;

    case "diagram":
      return <DiagramField field={field} width={width} />;

    case "checkbox":
      return <CheckboxField field={field} width={width} />;

    case "checklist":
      return <ChecklistField field={field} width={width} />;

    case "yes_no_grid":
      return <YesNoGridField field={field} />;

    case "table":
      return <TableField field={field} />;

    case "signature":
      return <SignatureField field={field} width={width} />;

    case "media":
      return <MediaField field={field} />;

    default:
      return (
        <FieldShell field={field} width={width}>
          <ScalarInput field={field} />
        </FieldShell>
      );
  }
}

export function FieldRenderer({ field, section }: { field: FormField; section: FormSection }) {
  if (field.visibleWhen) return <ConditionalField field={field} section={section} />;
  return <FieldBody field={field} section={section} />;
}

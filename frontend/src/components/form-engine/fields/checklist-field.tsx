"use client";

/** Multi-select checklist - risk factors, permitted uses on a consent, etc. */

import { useFormContext } from "react-hook-form";

import { FieldShell } from "@/components/form-engine/field-shell";
import { useFormLanguage } from "@/components/form-engine/language";
import { labelOf, type FieldWidth, type FormField } from "@/types/form-schema";

export function ChecklistField({ field, width }: { field: FormField; width: FieldWidth }) {
  const { register } = useFormContext();
  const { lang } = useFormLanguage();

  return (
    <FieldShell field={field} width={width}>
      <div className="flex flex-wrap gap-x-5 gap-y-2 pt-0.5">
        {(field.options ?? []).map((option) => (
          <label key={option.value} className="flex items-center gap-2 text-sm">
            {/* Multiple checkboxes on one name give RHF an array of checked values. */}
            <input
              type="checkbox"
              value={option.value}
              className="size-4 accent-[var(--primary)]"
              {...register(field.name)}
            />
            {labelOf(option, lang)}
          </label>
        ))}
      </div>
    </FieldShell>
  );
}

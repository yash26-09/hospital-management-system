"use client";

/** Yes/No/NA grids - risk factors, systemic review, pre-operative checklist. */

import { useFormContext } from "react-hook-form";

import { useFieldError } from "@/components/form-engine/field-shell";
import { Label } from "@/components/ui/label";
import type { FormField } from "@/types/form-schema";

const DEFAULT_OPTIONS = [
  { value: "yes", label: "Yes" },
  { value: "no", label: "No" },
  { value: "na", label: "N/A" },
];

export function YesNoGridField({ field }: { field: FormField }) {
  const { register } = useFormContext();
  const error = useFieldError(field.name);
  const options = field.options?.length ? field.options : DEFAULT_OPTIONS;

  return (
    <div className="col-span-1 space-y-2 sm:col-span-12">
      <Label>
        {field.label}
        {field.required && <span className="ml-1 text-destructive">*</span>}
      </Label>

      <div className="overflow-x-auto rounded-md border">
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="bg-muted/60">
              <th className="px-3 py-1.5 text-left text-xs font-medium uppercase tracking-wide text-muted-foreground">
                Item
              </th>
              {options.map((option) => (
                <th
                  key={option.value}
                  className="w-20 px-2 py-1.5 text-center text-xs font-medium uppercase tracking-wide text-muted-foreground"
                >
                  {option.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {(field.grid_rows ?? []).map((row) => (
              <tr key={row.name} className="border-t">
                <td className="px-3 py-1.5">
                  {row.label}
                  {row.label_mr && (
                    <span className="ml-2 text-muted-foreground">{row.label_mr}</span>
                  )}
                </td>
                {options.map((option) => (
                  <td key={option.value} className="px-2 py-1.5 text-center">
                    <input
                      type="radio"
                      value={option.value}
                      aria-label={`${row.label}: ${option.label}`}
                      className="size-4 accent-[var(--primary)]"
                      {...register(`${field.name}.${row.name}`)}
                    />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {field.help && !error && <p className="text-xs text-muted-foreground">{field.help}</p>}
      {error && (
        <p role="alert" className="text-xs font-medium text-destructive">
          {error}
        </p>
      )}
    </div>
  );
}

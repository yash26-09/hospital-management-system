"use client";

/**
 * Repeating table rows - prescription tables, medication grids, investigation
 * lists, round charts. Rows are added dynamically; the paper forms have a fixed
 * number of printed lines, but the digital version must not.
 */

import { Plus, Trash2 } from "lucide-react";
import { useFieldArray, useFormContext } from "react-hook-form";

import { errorAt } from "@/components/form-engine/field-shell";
import { MedicinePicker } from "@/components/form-engine/fields/medicine-picker";
import { useFormLanguage } from "@/components/form-engine/language";
import { Button } from "@/components/ui/button";
import { Input, Select } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { cn } from "@/lib/utils";
import { emptyRow, labelOf, type FormField } from "@/types/form-schema";

/**
 * Native input per column type. `time` matters: the backend validates a time
 * column as ISO `HH:MM`, so a free-text box would let staff type "9 am" and
 * then fail on save. Anything unlisted is a plain text input.
 */
const CELL_INPUT_TYPE: Partial<Record<FormField["type"], string>> = {
  number: "number",
  integer: "number",
  date: "date",
  time: "time",
};

function Cell({ field, column, index }: { field: FormField; column: FormField; index: number }) {
  const {
    register,
    formState: { errors },
  } = useFormContext();
  const { lang } = useFormLanguage();
  const path = `${field.name}.${index}.${column.name}`;
  const error = errorAt(errors, path);

  const input =
    column.suggest === "medicines" ? (
      <MedicinePicker name={path} invalid={Boolean(error)} className="h-8 min-w-48 text-sm" />
    ) : column.type === "select" ? (
      <Select aria-invalid={Boolean(error)} className="h-8 text-sm" {...register(path)}>
        <option value="">--</option>
        {(column.options ?? []).map((option) => (
          <option key={option.value} value={option.value}>
            {labelOf(option, lang)}
          </option>
        ))}
      </Select>
    ) : (
      <Input
        type={CELL_INPUT_TYPE[column.type] ?? "text"}
        step={column.type === "integer" ? 1 : column.type === "number" ? "any" : undefined}
        min={column.min ?? undefined}
        max={column.max ?? undefined}
        placeholder={column.placeholder ?? undefined}
        aria-invalid={Boolean(error)}
        className="h-8 text-sm"
        {...register(path)}
      />
    );

  return (
    <td className="p-1 align-top">
      {input}
      {error && (
        <span role="alert" className="mt-0.5 block text-[11px] text-destructive">
          {error}
        </span>
      )}
    </td>
  );
}

export function TableField({ field }: { field: FormField }) {
  const { control } = useFormContext();
  const { lang } = useFormLanguage();
  const { fields: rows, append, remove } = useFieldArray({ control, name: field.name });
  const columns = field.columns ?? [];
  const atMax = field.max_rows ? rows.length >= field.max_rows : false;

  return (
    <div className="col-span-1 space-y-2 sm:col-span-12">
      <Label>
        {labelOf(field, lang)}
        {field.required && <span className="ml-1 text-destructive">*</span>}
      </Label>

      {/* Wide clinical tables scroll horizontally rather than squashing columns. */}
      <div className="overflow-x-auto rounded-md border">
        <table className="w-full min-w-[640px] border-collapse text-sm">
          <thead>
            <tr className="bg-muted/60">
              {columns.map((column) => (
                <th
                  key={column.name}
                  className={cn(
                    "px-2 py-1.5 text-left text-xs font-medium uppercase tracking-wide text-muted-foreground",
                    column.width === "quarter" && "w-24",
                  )}
                >
                  {labelOf(column, lang)}
                  {column.required && <span className="ml-0.5 text-destructive">*</span>}
                </th>
              ))}
              <th className="w-10" />
            </tr>
          </thead>
          <tbody>
            {rows.map((row, index) => (
              <tr key={row.id} className="border-t">
                {columns.map((column) => (
                  <Cell key={column.name} field={field} column={column} index={index} />
                ))}
                <td className="p-1 align-top">
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="h-8 w-8 text-muted-foreground hover:text-destructive"
                    aria-label={`Remove row ${index + 1}`}
                    onClick={() => remove(index)}
                    disabled={rows.length <= 1}
                  >
                    <Trash2 />
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <Button
        type="button"
        variant="outline"
        size="sm"
        onClick={() => append(emptyRow(field))}
        disabled={atMax}
      >
        <Plus />
        Add row
      </Button>
      {field.help && <p className="text-xs text-muted-foreground">{field.help}</p>}
    </div>
  );
}

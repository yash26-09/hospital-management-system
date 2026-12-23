"use client";

/**
 * Signature capture: typed name + relation + date.
 *
 * The paper forms take a pen signature or a thumb impression. For the MVP a
 * typed name plus date is the legal equivalent we can capture reliably on a
 * shared clinic device; a drawn (canvas) signature can be added later by
 * writing to `image_key` without changing the stored shape.
 */

import { useFormContext } from "react-hook-form";

import { errorAt } from "@/components/form-engine/field-shell";
import { useFormLanguage } from "@/components/form-engine/language";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { cn } from "@/lib/utils";
import { labelOf, WIDTH_CLASS, type FieldWidth, type FormField } from "@/types/form-schema";

export function SignatureField({ field, width }: { field: FormField; width: FieldWidth }) {
  const {
    register,
    formState: { errors },
  } = useFormContext();
  const { lang } = useFormLanguage();

  const nameError = errorAt(errors, `${field.name}.name`) ?? errorAt(errors, field.name);

  return (
    <div className={cn(WIDTH_CLASS[width], "space-y-1.5")}>
      <Label htmlFor={`${field.name}.name`}>
        {labelOf(field, lang)}
        {field.required && <span className="ml-1 text-destructive">*</span>}
      </Label>

      <div className="space-y-2 rounded-md border bg-muted/30 p-3">
        <Input
          id={`${field.name}.name`}
          placeholder="Full name of signatory"
          aria-invalid={Boolean(nameError)}
          {...register(`${field.name}.name`)}
        />
        <div className="grid grid-cols-2 gap-2">
          <Input placeholder="Relation to patient" {...register(`${field.name}.relation`)} />
          <Input type="date" {...register(`${field.name}.date`)} />
        </div>
        <p className="text-[11px] leading-snug text-muted-foreground">
          Typing a name here records that the signatory consented on the date shown.
        </p>
      </div>

      {nameError && (
        <p role="alert" className="text-xs font-medium text-destructive">
          {nameError}
        </p>
      )}
    </div>
  );
}

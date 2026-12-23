"use client";

import * as React from "react";
import { useFormContext } from "react-hook-form";

import { useFormLanguage } from "@/components/form-engine/language";
import { Label } from "@/components/ui/label";
import { cn } from "@/lib/utils";
import { labelOf, WIDTH_CLASS, type FieldWidth, type FormField } from "@/types/form-schema";

/** Resolve a nested RHF error such as `prescription.0.medicine`. */
export function errorAt(errors: unknown, path: string): string | undefined {
  const node = path.split(".").reduce<unknown>((accumulator, segment) => {
    if (accumulator && typeof accumulator === "object") {
      return (accumulator as Record<string, unknown>)[segment];
    }
    return undefined;
  }, errors);
  const message = (node as { message?: unknown } | undefined)?.message;
  return typeof message === "string" ? message : undefined;
}

export function useFieldError(name: string): string | undefined {
  const {
    formState: { errors },
  } = useFormContext();
  return errorAt(errors, name);
}

export function FieldShell({
  field,
  width,
  children,
  className,
  labelFor,
}: {
  field: FormField;
  width: FieldWidth;
  children: React.ReactNode;
  className?: string;
  labelFor?: string;
}) {
  const error = useFieldError(field.name);
  const { lang } = useFormLanguage();

  return (
    <div className={cn(WIDTH_CLASS[width], "space-y-1.5", className)}>
      <Label htmlFor={labelFor ?? field.name}>
        {labelOf(field, lang)}
        {field.unit && <span className="ml-1 normal-case text-muted-foreground/80">({field.unit})</span>}
        {field.required && <span className="ml-1 text-destructive">*</span>}
        {/* In a translated view, keep the English alongside: staff mix the two,
            and the printed sheet is bilingual. */}
        {lang !== "en" && labelOf(field, lang) !== field.label && (
          <span className="ml-2 normal-case tracking-normal text-muted-foreground/70">
            {field.label}
          </span>
        )}
      </Label>

      {children}

      {field.help && !error && <p className="text-xs text-muted-foreground">{field.help}</p>}
      {error && (
        <p role="alert" className="text-xs font-medium text-destructive">
          {error}
        </p>
      )}
    </div>
  );
}

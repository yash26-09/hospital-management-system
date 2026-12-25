"use client";

/** A reference picture beside the questions. Click opens it full size. */

import { useFormLanguage } from "@/components/form-engine/language";
import { cn } from "@/lib/utils";
import { labelOf, WIDTH_CLASS, type FieldWidth, type FormField } from "@/types/form-schema";

export function DiagramField({ field, width }: { field: FormField; width: FieldWidth }) {
  const { lang } = useFormLanguage();
  if (!field.image) return null;
  const src = `/diagrams/${field.image}`;
  const label = labelOf(field, lang);

  return (
    <figure className={cn(WIDTH_CLASS[width], "space-y-1.5")}>
      <figcaption className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
        {label}
      </figcaption>
      <a
        href={src}
        target="_blank"
        rel="noopener noreferrer"
        title="Open full size"
        className="inline-block overflow-hidden rounded-md border bg-white"
      >
        {/* A small static file; next/image would add nothing. */}
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={src} alt={label} loading="lazy" className="block h-auto max-h-[600px] max-w-full" />
      </a>
    </figure>
  );
}

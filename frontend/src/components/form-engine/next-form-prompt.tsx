"use client";

/**
 * "What happens to this patient next" - driven by the schema's `next_forms`.
 *
 * Each branch is a clinical decision, not a filename: "Patient is being
 * admitted", "Patient is going for surgery". Nothing opens until somebody
 * picks one, because the software cannot make that call - most OPD patients go
 * home, and creating a surgical consent for each of them would be worse than an
 * extra click.
 */

import * as React from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, Check, House } from "lucide-react";

import { useFormLanguage } from "@/components/form-engine/language";
import { Button } from "@/components/ui/button";
import { api, ApiError } from "@/lib/api";
import { labelOf, type NextForm } from "@/types/form-schema";

export function NextFormPrompt({
  options,
  patientId,
  completedTitle,
  onDismiss,
}: {
  options: NextForm[];
  patientId: string;
  completedTitle: string;
  /** "Patient is going home" - the caller decides where that goes. */
  onDismiss: () => void;
}) {
  const router = useRouter();
  const { lang } = useFormLanguage();
  const [starting, setStarting] = React.useState<string | null>(null);
  const [error, setError] = React.useState<string | null>(null);

  const start = async (option: NextForm) => {
    setStarting(option.key);
    setError(null);
    try {
      // Created as a draft so page 2+ and any media fields have a record to
      // attach to straight away.
      const instance = await api.createFormInstance({
        patient_id: patientId,
        form_key: option.key,
        status: "draft",
      });
      router.push(`/forms/${instance.id}`);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Could not open that form");
      setStarting(null);
    }
  };

  return (
    <div className="rounded-2xl border border-primary/30 bg-primary-soft/60 p-5">
      <p className="flex items-center gap-2 text-sm font-medium text-primary-strong">
        <Check className="size-4" />
        {completedTitle} saved.
      </p>
      <p className="mt-2 text-sm">What happens to this patient next?</p>

      {error && (
        <p role="alert" className="mt-2 text-sm font-medium text-destructive">
          {error}
        </p>
      )}

      <ul className="mt-4 space-y-2">
        {options.map((option) => (
          <li key={option.key}>
            <button
              type="button"
              onClick={() => start(option)}
              disabled={starting !== null}
              className="flex w-full items-center gap-3 rounded-xl border bg-card px-4 py-3 text-left transition-colors hover:border-primary hover:bg-accent/40 disabled:opacity-60"
            >
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium">{labelOf(option, lang)}</p>
                {option.description && (
                  <p className="text-xs text-muted-foreground">{option.description}</p>
                )}
              </div>
              <ArrowRight className="size-4 shrink-0 text-primary" />
            </button>
          </li>
        ))}
      </ul>

      <Button
        type="button"
        variant="outline"
        onClick={onDismiss}
        disabled={starting !== null}
        className="mt-3 gap-2"
      >
        <House className="size-4" />
        Nothing further - patient is going home
      </Button>
    </div>
  );
}

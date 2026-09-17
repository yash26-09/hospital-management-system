"use client";

/**
 * "What gets filled next" - driven by the schema's `next_form_key`.
 *
 * The clinic's paper workflow is a sequence: the OPD sheet, then the indoor
 * folder if the patient is admitted. This offers the next form rather than
 * opening it automatically, because most OPD patients go home - creating an
 * empty admission folder for each of them would be worse than an extra click.
 */

import * as React from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, Check } from "lucide-react";

import { Button } from "@/components/ui/button";
import { api, ApiError, type FormSchemaSummary } from "@/lib/api";

export function NextFormPrompt({
  nextFormKey,
  patientId,
  completedTitle,
  onDismiss,
}: {
  nextFormKey: string;
  patientId: string;
  completedTitle: string;
  /** Called for "Not now" - the caller decides where that goes. */
  onDismiss: () => void;
}) {
  const router = useRouter();
  const [schema, setSchema] = React.useState<FormSchemaSummary | null>(null);
  const [starting, setStarting] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    api
      .getFormSchema(nextFormKey)
      .then(setSchema)
      .catch(() => setError(`The "${nextFormKey}" form is not available.`));
  }, [nextFormKey]);

  const start = async () => {
    setStarting(true);
    setError(null);
    try {
      // Created as a draft so its media fields and page 2+ have a record to
      // attach to straight away.
      const instance = await api.createFormInstance({
        patient_id: patientId,
        form_key: nextFormKey,
        status: "draft",
      });
      router.push(`/forms/${instance.id}`);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Could not start that form");
      setStarting(false);
    }
  };

  return (
    <div className="rounded-2xl border border-primary/30 bg-primary-soft/60 p-5">
      <p className="flex items-center gap-2 text-sm font-medium text-primary-strong">
        <Check className="size-4" />
        {completedTitle} saved.
      </p>

      {schema ? (
        <>
          <p className="mt-2 text-sm">
            If this patient is being admitted, the next sheet is{" "}
            <strong>{schema.title}</strong>
            {schema.title_mr && (
              <span className="text-muted-foreground"> ({schema.title_mr})</span>
            )}
            .
          </p>
          {schema.description && (
            <p className="mt-1 text-xs text-muted-foreground">{schema.description}</p>
          )}
        </>
      ) : (
        !error && <p className="mt-2 text-sm text-muted-foreground">Checking what comes next...</p>
      )}

      {error && (
        <p role="alert" className="mt-2 text-sm font-medium text-destructive">
          {error}
        </p>
      )}

      <div className="mt-4 flex flex-wrap gap-2">
        <Button type="button" onClick={start} disabled={starting || !schema}>
          {starting ? "Opening..." : `Continue to ${schema?.title ?? "next form"}`}
          <ArrowRight />
        </Button>
        <Button type="button" variant="outline" onClick={onDismiss} disabled={starting}>
          Not now - patient is going home
        </Button>
      </div>
    </div>
  );
}

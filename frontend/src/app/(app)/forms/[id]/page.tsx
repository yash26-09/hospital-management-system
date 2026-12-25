"use client";

/**
 * Fill or review one form. Every form in the system routes through this page -
 * the schema decides what renders.
 */

import * as React from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, Printer } from "lucide-react";

import { FormRenderer } from "@/components/form-engine/form-renderer";
import { useFormLanguage } from "@/components/form-engine/language";
import { NextFormPrompt } from "@/components/form-engine/next-form-prompt";
import { Badge } from "@/components/ui/badge";
import { Button, buttonVariants } from "@/components/ui/button";
import {
  api,
  ApiError,
  describeIssues,
  tokens,
  type FormInstance,
  type ValidationIssue,
} from "@/lib/api";
import { formatDateTime } from "@/lib/utils";
import type { FormData } from "@/types/form-schema";

export default function FormInstancePage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [instance, setInstance] = React.useState<FormInstance | null>(null);
  const [issues, setIssues] = React.useState<ValidationIssue[]>([]);
  const [error, setError] = React.useState<string | null>(null);
  const [savedAt, setSavedAt] = React.useState<Date | null>(null);
  /** Set once submitted, when the schema names a follow-on sheet. */
  const [done, setDone] = React.useState(false);
  const { lang } = useFormLanguage();

  React.useEffect(() => {
    if (!id) return;
    api
      .getFormInstance(id)
      .then(setInstance)
      .catch(() => setError("Could not open this form"));
  }, [id]);

  const persist = React.useCallback(
    async (data: FormData, status: "draft" | "submitted") => {
      setError(null);
      setIssues([]);
      try {
        const updated = await api.updateFormInstance(id, { data, status });
        setInstance(updated);
        setSavedAt(new Date());
        if (status === "submitted") {
          // A schema that names a follow-on sheet offers it instead of
          // navigating away - the OPD -> admission hand-off.
          if ((updated.schema_definition.next_forms ?? []).length > 0) {
            setDone(true);
            return;
          }
          router.push(`/patients/${updated.patient_id}`);
        }
      } catch (caught) {
        if (caught instanceof ApiError && caught.issues?.length) {
          setIssues(caught.issues);
          setError(
            describeIssues(caught.issues, status === "submitted" ? " before submitting" : ""),
          );
        } else {
          setError(caught instanceof ApiError ? caught.message : "Could not save this form");
        }
        // Reject so the renderer knows the save failed: "Save & next" must not
        // advance and a media field must not upload on top of an unsaved form.
        throw caught;
      }
    },
    [id, router],
  );

  /** The PDF route needs the bearer token, so fetch it and open the blob. */
  const openPdf = async () => {
    const response = await fetch(api.formInstancePdfUrl(id, lang), {
      headers: { Authorization: `Bearer ${tokens.access() ?? ""}` },
    });
    if (!response.ok) {
      setError("Could not generate the PDF");
      return;
    }
    const url = URL.createObjectURL(await response.blob());
    window.open(url, "_blank", "noopener,noreferrer");
    setTimeout(() => URL.revokeObjectURL(url), 60_000);
  };

  if (error && !instance) return <p className="text-sm font-medium text-destructive">{error}</p>;
  if (!instance) return <p className="text-sm text-muted-foreground">Loading form...</p>;

  // Only drafts are editable - the API refuses changes to anything else.
  const readOnly = instance.status !== "draft";
  const nextForms = instance.schema_definition.next_forms ?? [];

  if (done && nextForms.length > 0) {
    return (
      <div className="mx-auto max-w-2xl">
        <NextFormPrompt
          options={nextForms}
          patientId={instance.patient_id}
          completedTitle={instance.schema_title}
          onDismiss={() => router.push(`/patients/${instance.patient_id}`)}
        />
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="no-print flex flex-wrap items-center gap-3">
        <Link
          href={`/patients/${instance.patient_id}`}
          className={buttonVariants({ variant: "ghost", size: "icon" })}
          aria-label="Back to patient record"
        >
          <ArrowLeft />
        </Link>
        <div>
          <h1 className="text-lg font-semibold">{instance.schema_title}</h1>
          <p className="text-xs text-muted-foreground">
            v{instance.form_version} · started {formatDateTime(instance.created_at)}
            {savedAt && ` · saved ${formatDateTime(savedAt)}`}
          </p>
        </div>
        <Badge variant={instance.status === "submitted" ? "success" : "warning"}>
          {instance.status}
        </Badge>
        <div className="flex-1" />
        <Button variant="outline" onClick={openPdf}>
          <Printer />
          PDF
        </Button>
      </div>

      {error && (
        <p role="alert" className="text-sm font-medium text-destructive">
          {error}
        </p>
      )}

      {readOnly && (
        <p className="rounded-md border bg-muted/40 p-3 text-sm text-muted-foreground">
          This form has been submitted and is now read-only, so the signed record cannot be
          changed. Corrections need an amendment, which is not supported yet.
        </p>
      )}

      <FormRenderer
        key={instance.id}
        definition={instance.schema_definition}
        initialData={instance.data}
        patientId={instance.patient_id}
        formInstanceId={instance.id}
        readOnly={readOnly}
        serverIssues={issues}
        onSubmit={(data) => persist(data, "submitted")}
        onSaveDraft={(data) => persist(data, "draft")}
      />
    </div>
  );
}

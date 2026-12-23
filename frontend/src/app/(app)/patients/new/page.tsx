"use client";

/**
 * New patient = the clinic's two-sheet OPD case paper.
 *
 * On paper, registration and the first visit are one act of filling: the sheet
 * carries the name, address and mobile in its own header. So this page opens the
 * whole pad rather than asking for demographics first and clinical detail later.
 *
 * The first save creates the patient AND the case paper in one transaction
 * (`POST /patients/intake`); every save after that patches the same draft, so
 * "Save & next" and "Fill remaining later" never produce duplicate records.
 */

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft } from "lucide-react";

import { FormRenderer } from "@/components/form-engine/form-renderer";
import { NextFormPrompt } from "@/components/form-engine/next-form-prompt";
import { buttonVariants } from "@/components/ui/button";
import {
  api,
  ApiError,
  INTAKE_FORM_KEY,
  type Patient,
  type ValidationIssue,
} from "@/lib/api";
import type { FormData, FormDefinition } from "@/types/form-schema";

export default function NewPatientPage() {
  const router = useRouter();
  const [definition, setDefinition] = React.useState<FormDefinition | null>(null);
  const [title, setTitle] = React.useState("New patient");
  const [patient, setPatient] = React.useState<Patient | null>(null);
  const [instanceId, setInstanceId] = React.useState<string | undefined>();
  const [issues, setIssues] = React.useState<ValidationIssue[]>([]);
  const [error, setError] = React.useState<string | null>(null);
  /** Patient id once the sheet is submitted - switches to the "what next" step. */
  const [done, setDone] = React.useState<string | null>(null);

  // Stable identity: FormRenderer seeds react-hook-form from this on mount only.
  const initialData = React.useMemo<FormData>(
    () => ({ visit_date: new Date().toISOString().slice(0, 10) }),
    [],
  );

  React.useEffect(() => {
    api
      .getFormSchema(INTAKE_FORM_KEY)
      .then((schema) => {
        setDefinition(schema.definition);
        setTitle(schema.title);
      })
      .catch(() =>
        setError(
          `Could not load the "${INTAKE_FORM_KEY}" form. Has it been imported into form_schemas?`,
        ),
      );
  }, []);

  /**
   * Create on first save, patch thereafter. Returns the record id so callers can
   * chain a status change. Throws so the wizard stays on the current page.
   */
  const persist = React.useCallback(
    async (data: FormData): Promise<string> => {
      setError(null);
      setIssues([]);
      try {
        if (!instanceId) {
          const result = await api.patientIntake({ form_key: INTAKE_FORM_KEY, data });
          setPatient(result.patient);
          setInstanceId(result.form_instance_id);
          return result.form_instance_id;
        }
        await api.updateFormInstance(instanceId, { data, status: "draft" });
        return instanceId;
      } catch (caught) {
        if (caught instanceof ApiError && caught.issues?.length) {
          setIssues(caught.issues);
          setError(`${caught.issues.length} field(s) need attention.`);
        } else {
          setError(caught instanceof ApiError ? caught.message : "Could not save this case paper");
        }
        throw caught;
      }
    },
    [instanceId],
  );

  const handleSaveDraft = async (data: FormData) => {
    try {
      const id = await persist(data);
      const target = patient?.id ?? (await api.getFormInstance(id)).patient_id;
      router.push(`/patients/${target}`);
    } catch {
      // persist() already surfaced the reason; keep the user on the form.
    }
  };

  const handleSubmit = async (data: FormData) => {
    try {
      const id = await persist(data);
      const finished = await api.updateFormInstance(id, { status: "submitted" });
      // If the schema names a follow-on sheet, offer it instead of navigating
      // away - this is the OPD -> admission hand-off.
      if ((definition?.next_forms ?? []).length > 0) {
        setDone(finished.patient_id);
        return;
      }
      router.push(`/patients/${finished.patient_id}`);
    } catch (caught) {
      if (caught instanceof ApiError && caught.issues?.length) {
        setIssues(caught.issues);
        setError(`${caught.issues.length} field(s) need attention before submitting.`);
      }
    }
  };

  if (error && !definition) {
    return <p className="text-sm font-medium text-destructive">{error}</p>;
  }
  if (!definition) {
    return <p className="text-sm text-muted-foreground">Loading case paper...</p>;
  }

  if (done && (definition.next_forms ?? []).length > 0) {
    return (
      <div className="mx-auto max-w-2xl">
        <NextFormPrompt
          options={definition.next_forms ?? []}
          patientId={done}
          completedTitle={title}
          onDismiss={() => router.push(`/patients/${done}`)}
        />
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="no-print flex flex-wrap items-center gap-3">
        <Link
          href="/patients"
          className={buttonVariants({ variant: "ghost", size: "icon" })}
          aria-label="Back to patients"
        >
          <ArrowLeft />
        </Link>
        <div>
          <h1 className="text-lg font-semibold">{title}</h1>
          <p className="text-xs text-muted-foreground">
            {patient
              ? `Registered as ${patient.mrn} - saved as a draft`
              : "Registration and the first visit are saved together"}
          </p>
        </div>
      </div>

      {error && (
        <p role="alert" className="text-sm font-medium text-destructive">
          {error}
        </p>
      )}

      <FormRenderer
        definition={definition}
        initialData={initialData}
        patientId={patient?.id ?? ""}
        formInstanceId={instanceId}
        serverIssues={issues}
        submitLabel="Save & finish"
        draftLabel="Fill remaining later"
        onAdvance={persist}
        onSaveDraft={handleSaveDraft}
        onSubmit={handleSubmit}
      />
    </div>
  );
}

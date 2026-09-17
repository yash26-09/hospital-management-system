"use client";

/** One patient record: every filled form and every piece of consent media. */

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { FilePlus2, FileText } from "lucide-react";

import { MediaGallery } from "@/components/media-gallery";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  api,
  type FormInstanceSummary,
  type FormSchemaSummary,
  type MediaAsset,
  type Patient,
} from "@/lib/api";
import { formatDateTime } from "@/lib/utils";

const STATUS_VARIANT = {
  draft: "warning",
  submitted: "success",
  amended: "secondary",
} as const;

export default function PatientRecordPage() {
  const { id } = useParams<{ id: string }>();
  const [patient, setPatient] = React.useState<Patient | null>(null);
  const [forms, setForms] = React.useState<FormInstanceSummary[]>([]);
  const [schemas, setSchemas] = React.useState<FormSchemaSummary[]>([]);
  const [media, setMedia] = React.useState<MediaAsset[]>([]);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    if (!id) return;
    // Fired in parallel - the record view should not wait on three round trips.
    Promise.all([
      api.getPatient(id),
      api.listFormInstances({ patient_id: id, limit: 100 }),
      api.listFormSchemas(),
      api.listMedia({ patient_id: id, limit: 100 }),
    ])
      .then(([patientResult, formsPage, schemaList, mediaPage]) => {
        setPatient(patientResult);
        setForms(formsPage.items);
        setSchemas(schemaList);
        setMedia(mediaPage.items);
      })
      .catch(() => setError("Could not load this patient record"));
  }, [id]);

  const titleFor = React.useCallback(
    (key: string) => schemas.find((schema) => schema.key === key)?.title ?? key,
    [schemas],
  );

  if (error) return <p className="text-sm font-medium text-destructive">{error}</p>;
  if (!patient) return <p className="text-sm text-muted-foreground">Loading record...</p>;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start gap-3">
        <div>
          <h1 className="text-xl font-semibold">{patient.full_name}</h1>
          <p className="text-sm text-muted-foreground">
            {patient.mrn}
            {patient.age_years ? ` · ${patient.age_years}y` : ""}
            {patient.sex ? ` · ${patient.sex}` : ""}
            {patient.phone ? ` · ${patient.phone}` : ""}
            {patient.blood_group ? ` · ${patient.blood_group}` : ""}
          </p>
        </div>
        <div className="flex-1" />
        <Link
          href={`/patients/${patient.id}/forms/new`}
          className={buttonVariants({ className: "gap-2" })}
        >
          <FilePlus2 className="size-4" />
          New form
        </Link>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Case papers &amp; forms</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          {forms.length === 0 ? (
            <p className="p-6 text-sm text-muted-foreground">
              No forms filled for this patient yet.
            </p>
          ) : (
            <ul className="divide-y">
              {forms.map((form) => (
                <li key={form.id}>
                  <Link
                    href={`/forms/${form.id}`}
                    className="flex items-center gap-3 px-4 py-3 transition-colors hover:bg-accent/40"
                  >
                    <FileText className="size-4 shrink-0 text-muted-foreground" />
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-medium">{titleFor(form.form_key)}</p>
                      <p className="text-xs text-muted-foreground">
                        {formatDateTime(form.created_at)} · v{form.form_version}
                      </p>
                    </div>
                    <Badge variant={STATUS_VARIANT[form.status]}>{form.status}</Badge>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Consent media</CardTitle>
        </CardHeader>
        <CardContent>
          <MediaGallery assets={media} />
        </CardContent>
      </Card>
    </div>
  );
}

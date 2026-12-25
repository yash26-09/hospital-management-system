"use client";

import * as React from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Plus, Search } from "lucide-react";

import { UnfinishedForms } from "@/components/patients/unfinished-forms";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { api, ApiError, type PatientSummary } from "@/lib/api";
import { formatDate } from "@/lib/utils";

export default function PatientsPage() {
  // useSearchParams needs a Suspense boundary, or the production build fails.
  return (
    <React.Suspense fallback={<p className="text-sm text-muted-foreground">Loading patients...</p>}>
      <PatientList />
    </React.Suspense>
  );
}

function PatientList() {
  // `?q=` comes from the top-bar search, which lands here.
  const urlQuery = useSearchParams().get("q") ?? "";
  const [query, setQuery] = React.useState(urlQuery);
  // A new top-bar search while already on this page replaces the box's text.
  const [lastUrlQuery, setLastUrlQuery] = React.useState(urlQuery);
  if (urlQuery !== lastUrlQuery) {
    setLastUrlQuery(urlQuery);
    setQuery(urlQuery);
  }
  const [patients, setPatients] = React.useState<PatientSummary[]>([]);
  const [total, setTotal] = React.useState(0);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  // Debounced so typing in the search box does not fire a request per keystroke.
  React.useEffect(() => {
    const timer = setTimeout(() => {
      setLoading(true);
      api
        .listPatients({ q: query || undefined, limit: 50 })
        .then((page) => {
          setPatients(page.items);
          setTotal(page.total);
        })
        .catch((caught) => setError(caught instanceof ApiError ? caught.message : "Failed to load"))
        .finally(() => setLoading(false));
    }, 250);
    return () => clearTimeout(timer);
  }, [query]);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-xl font-semibold">Patients</h1>
        <Badge variant="secondary">{total}</Badge>
        <div className="flex-1" />
        <div className="relative">
          <Search className="pointer-events-none absolute left-2.5 top-2.5 size-4 text-muted-foreground" />
          <Input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Name, MRN or phone"
            className="w-64 pl-8"
            aria-label="Search patients"
          />
        </div>
        {/* Opens the full two-sheet case paper - registration is the form header. */}
        <Link href="/patients/new" className={buttonVariants({ className: "gap-2" })}>
          <Plus className="size-4" />
          New patient
        </Link>
      </div>

      {error && (
        <p role="alert" className="text-sm font-medium text-destructive">
          {error}
        </p>
      )}

      {/* Out of the way while someone is looking for a patient. */}
      {!query && <UnfinishedForms />}

      <Card>
        <CardContent className="p-0">
          {loading && patients.length === 0 ? (
            <p className="p-6 text-sm text-muted-foreground">Loading patients...</p>
          ) : patients.length === 0 ? (
            <p className="p-6 text-sm text-muted-foreground">
              {query ? "No patients match that search." : "No patients registered yet."}
            </p>
          ) : (
            <ul className="divide-y">
              {patients.map((patient) => (
                <li key={patient.id}>
                  <Link
                    href={`/patients/${patient.id}`}
                    className="flex items-center gap-4 px-4 py-3 transition-colors hover:bg-accent/40"
                  >
                    <div className="min-w-0 flex-1">
                      <p className="truncate font-medium">{patient.full_name}</p>
                      <p className="text-xs text-muted-foreground">
                        {patient.mrn}
                        {patient.age_years ? ` · ${patient.age_years}y` : ""}
                        {patient.sex ? ` · ${patient.sex}` : ""}
                        {patient.phone ? ` · ${patient.phone}` : ""}
                      </p>
                    </div>
                    <span className="shrink-0 text-xs text-muted-foreground">
                      {formatDate(patient.created_at)}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

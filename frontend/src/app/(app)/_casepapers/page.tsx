"use client";

/**
 * Casepaper Ledger - the clinic's home screen.
 *
 * Every row comes from one joined query on the server (`GET /casepapers`), which
 * never ships the `data` JSONB. The full record loads only when a row is opened
 * in the detail panel.
 */

import * as React from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import {
  CalendarDays,
  Eye,
  FileText,
  MoreHorizontal,
  Pencil,
  Plus,
  RotateCcw,
  Search,
} from "lucide-react";

import { CasepaperDetailPanel } from "@/components/casepapers/casepaper-detail-panel";
import { buttonVariants } from "@/components/ui/button";
import { Select } from "@/components/ui/input";
import { StatusBadge } from "@/components/ui/status-badge";
import {
  api,
  ApiError,
  type CasepaperRow,
  type Clinician,
  type FormStatus,
} from "@/lib/api";
import { cn, formatDate } from "@/lib/utils";

const PAGE_SIZE = 10;

const STATUS_OPTIONS: { value: FormStatus; label: string }[] = [
  { value: "draft", label: "Draft" },
  { value: "submitted", label: "Completed" },
  // No "Amended" option: nothing can produce that status until an amendment
  // workflow exists (the API refuses it), so the filter could never match.
];

interface FilterState {
  q: string;
  dateFrom: string;
  dateTo: string;
  caseType: string;
  status: string;
  doctorId: string;
}

const EMPTY_FILTERS: FilterState = {
  q: "",
  dateFrom: "",
  dateTo: "",
  caseType: "",
  status: "",
  doctorId: "",
};

function fieldClass(extra?: string) {
  return cn(
    "h-9 rounded-lg border border-input bg-card px-2.5 text-sm outline-none transition-shadow focus-visible:ring-2 focus-visible:ring-ring",
    extra,
  );
}

function RowActions({ row, onView }: { row: CasepaperRow; onView: () => void }) {
  const [open, setOpen] = React.useState(false);
  const ref = React.useRef<HTMLDivElement>(null);

  React.useEffect(() => {
    if (!open) return;
    const close = (event: MouseEvent) => {
      if (!ref.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, [open]);

  return (
    <div className="flex items-center gap-0.5">
      <button
        type="button"
        onClick={onView}
        aria-label={`View ${row.ref}`}
        className="rounded-md p-1.5 text-muted-foreground transition-colors hover:bg-accent hover:text-primary"
      >
        <Eye className="size-4" />
      </button>
      <Link
        href={`/forms/${row.id}`}
        aria-label={`Edit ${row.ref}`}
        className="rounded-md p-1.5 text-muted-foreground transition-colors hover:bg-accent hover:text-primary"
      >
        <Pencil className="size-4" />
      </Link>
      <div className="relative" ref={ref}>
        <button
          type="button"
          onClick={() => setOpen((value) => !value)}
          aria-label={`More actions for ${row.ref}`}
          aria-haspopup="menu"
          className="rounded-md p-1.5 text-muted-foreground transition-colors hover:bg-accent hover:text-primary"
        >
          <MoreHorizontal className="size-4" />
        </button>
        {open && (
          <div
            role="menu"
            className="absolute right-0 z-10 mt-1 w-44 overflow-hidden rounded-lg border bg-popover py-1 text-sm shadow-lg"
          >
            <Link
              href={`/patients/${row.patient_id}`}
              className="block px-3 py-2 transition-colors hover:bg-accent"
            >
              Open patient record
            </Link>
            <a
              href={api.formInstancePdfUrl(row.id)}
              onClick={(event) => {
                event.preventDefault();
                onView();
                setOpen(false);
              }}
              className="block px-3 py-2 transition-colors hover:bg-accent"
            >
              Details &amp; PDF
            </a>
          </div>
        )}
      </div>
    </div>
  );
}

export default function CasepaperLedgerPage() {
  // useSearchParams needs a Suspense boundary to keep the route prerenderable.
  return (
    <React.Suspense
      fallback={<p className="text-sm text-muted-foreground">Loading ledger...</p>}
    >
      <CasepaperLedger />
    </React.Suspense>
  );
}

function CasepaperLedger() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const initialQuery = searchParams.get("q") ?? "";

  const [filters, setFilters] = React.useState<FilterState>({
    ...EMPTY_FILTERS,
    q: initialQuery,
  });
  const [rows, setRows] = React.useState<CasepaperRow[]>([]);
  const [total, setTotal] = React.useState(0);
  const [page, setPage] = React.useState(0);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);
  const [selected, setSelected] = React.useState<CasepaperRow | null>(null);

  const [caseTypes, setCaseTypes] = React.useState<string[]>([]);
  const [clinicians, setClinicians] = React.useState<Clinician[]>([]);

  // A global search from the topbar arrives as ?q= - reflect it into the filters.
  React.useEffect(() => {
    setFilters((current) => ({ ...current, q: searchParams.get("q") ?? "" }));
    setPage(0);
  }, [searchParams]);

  React.useEffect(() => {
    Promise.all([api.listCaseTypes(), api.listClinicians()])
      .then(([types, people]) => {
        setCaseTypes(types);
        setClinicians(people);
      })
      .catch(() => undefined);
  }, []);

  // Debounced: typing in "Search in results" must not fire a request per keystroke.
  React.useEffect(() => {
    const timer = setTimeout(() => {
      setLoading(true);
      api
        .listCasepapers({
          q: filters.q || undefined,
          date_from: filters.dateFrom || undefined,
          date_to: filters.dateTo || undefined,
          case_type: filters.caseType || undefined,
          status: (filters.status as FormStatus) || undefined,
          doctor_id: filters.doctorId || undefined,
          limit: PAGE_SIZE,
          offset: page * PAGE_SIZE,
        })
        .then((result) => {
          setRows(result.items);
          setTotal(result.total);
          setError(null);
        })
        .catch((caught) =>
          setError(caught instanceof ApiError ? caught.message : "Could not load casepapers"),
        )
        .finally(() => setLoading(false));
    }, 250);
    return () => clearTimeout(timer);
  }, [filters, page]);

  const update = (patch: Partial<FilterState>) => {
    setFilters((current) => ({ ...current, ...patch }));
    setPage(0);
  };

  const reset = () => {
    setFilters(EMPTY_FILTERS);
    setPage(0);
    router.replace("/casepapers");
  };

  const pageCount = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const from = total === 0 ? 0 : page * PAGE_SIZE + 1;
  const to = Math.min(total, (page + 1) * PAGE_SIZE);

  // Window the page buttons so a long ledger cannot overflow the row.
  const pageButtons = React.useMemo(() => {
    const all = Array.from({ length: pageCount }, (_, index) => index);
    if (pageCount <= 7) return all;
    const near = all.filter((index) => Math.abs(index - page) <= 1);
    const set = new Set([0, 1, ...near, pageCount - 1]);
    const sorted = [...set].sort((a, b) => a - b);
    const withGaps: (number | "gap")[] = [];
    sorted.forEach((index, position) => {
      if (position > 0 && index - sorted[position - 1] > 1) withGaps.push("gap");
      withGaps.push(index);
    });
    return withGaps;
  }, [pageCount, page]);

  return (
    <div className="flex min-h-0 flex-col gap-4 xl:flex-row">
      <div className="min-w-0 flex-1">
        <div className="rounded-2xl border bg-card p-4 sm:p-5">
          <div className="flex flex-wrap items-start gap-3">
            <span className="flex size-11 items-center justify-center rounded-xl bg-primary-soft text-primary">
              <FileText className="size-5" />
            </span>
            <div className="min-w-0 flex-1">
              <h1 className="text-2xl font-bold tracking-tight">Casepaper Ledger</h1>
              <p className="text-sm text-muted-foreground">
                Manage and view all patient casepapers, forms, documents and media in one place.
              </p>
            </div>
            <Link
              href="/patients/new"
              className={buttonVariants({ className: "gap-2 rounded-xl px-5" })}
            >
              <Plus className="size-4" />
              New Casepaper
            </Link>
          </div>

          {/* --- filters ------------------------------------------------- */}
          <div className="mt-5 flex flex-wrap items-end gap-3 rounded-xl border bg-muted/40 p-3">
            <div className="flex items-center gap-2 rounded-lg border bg-card px-2.5 py-1">
              <CalendarDays className="size-4 shrink-0 text-primary" />
              <input
                type="date"
                aria-label="Visit date from"
                value={filters.dateFrom}
                onChange={(event) => update({ dateFrom: event.target.value })}
                className="h-8 bg-transparent text-sm outline-none"
              />
              <span className="text-muted-foreground">&rarr;</span>
              <input
                type="date"
                aria-label="Visit date to"
                value={filters.dateTo}
                onChange={(event) => update({ dateTo: event.target.value })}
                className="h-8 bg-transparent text-sm outline-none"
              />
            </div>

            <label className="flex flex-col gap-1">
              <span className="text-[11px] font-medium text-muted-foreground">Case Type</span>
              <Select
                value={filters.caseType}
                onChange={(event) => update({ caseType: event.target.value })}
                className={fieldClass("w-36 capitalize")}
              >
                <option value="">All</option>
                {caseTypes.map((type) => (
                  <option key={type} value={type}>
                    {type.toUpperCase()}
                  </option>
                ))}
              </Select>
            </label>

            <label className="flex flex-col gap-1">
              <span className="text-[11px] font-medium text-muted-foreground">Status</span>
              <Select
                value={filters.status}
                onChange={(event) => update({ status: event.target.value })}
                className={fieldClass("w-36")}
              >
                <option value="">All</option>
                {STATUS_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </Select>
            </label>

            <label className="flex flex-col gap-1">
              <span className="text-[11px] font-medium text-muted-foreground">Doctor</span>
              <Select
                value={filters.doctorId}
                onChange={(event) => update({ doctorId: event.target.value })}
                className={fieldClass("w-40")}
              >
                <option value="">All</option>
                {clinicians.map((person) => (
                  <option key={person.id} value={person.id}>
                    {person.full_name}
                  </option>
                ))}
              </Select>
            </label>

            <div className="relative min-w-48 flex-1">
              <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
              <input
                value={filters.q}
                onChange={(event) => update({ q: event.target.value })}
                placeholder="Search in results..."
                aria-label="Search in results"
                className={fieldClass("w-full pl-9")}
              />
            </div>

            <button
              type="button"
              onClick={reset}
              className="flex h-9 items-center gap-1.5 rounded-lg border bg-card px-3 text-sm text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
            >
              <RotateCcw className="size-4" />
              Reset
            </button>
          </div>

          {error && (
            <p role="alert" className="mt-3 text-sm font-medium text-destructive">
              {error}
            </p>
          )}

          {/* --- table --------------------------------------------------- */}
          <div className="thin-scroll mt-4 overflow-x-auto rounded-xl border">
            <table className="w-full min-w-[920px] border-collapse text-sm">
              <thead>
                <tr className="bg-muted/60 text-left text-xs uppercase tracking-wide text-muted-foreground">
                  <th className="w-12 px-3 py-3 font-medium">#</th>
                  <th className="px-3 py-3 font-medium">Casepaper ID</th>
                  <th className="px-3 py-3 font-medium">Patient Name</th>
                  <th className="px-3 py-3 font-medium">Patient ID</th>
                  <th className="px-3 py-3 font-medium">Visit Date</th>
                  <th className="px-3 py-3 font-medium">Doctor</th>
                  <th className="px-3 py-3 font-medium">Case Type</th>
                  <th className="px-3 py-3 font-medium">Status</th>
                  <th className="px-3 py-3 font-medium">Actions</th>
                </tr>
              </thead>
              <tbody>
                {loading && rows.length === 0 ? (
                  <tr>
                    <td colSpan={9} className="px-3 py-10 text-center text-muted-foreground">
                      Loading casepapers...
                    </td>
                  </tr>
                ) : rows.length === 0 ? (
                  <tr>
                    <td colSpan={9} className="px-3 py-10 text-center text-muted-foreground">
                      No casepapers match these filters.
                    </td>
                  </tr>
                ) : (
                  rows.map((row, index) => (
                    <tr
                      key={row.id}
                      onClick={() => setSelected(row)}
                      className={cn(
                        "cursor-pointer border-t transition-colors hover:bg-accent/40",
                        selected?.id === row.id && "bg-primary-soft/60",
                      )}
                    >
                      <td className="px-3 py-3 text-muted-foreground">
                        {page * PAGE_SIZE + index + 1}
                      </td>
                      <td className="px-3 py-3 font-medium text-primary">{row.ref}</td>
                      <td className="px-3 py-3">{row.patient_name}</td>
                      <td className="px-3 py-3 text-muted-foreground">{row.patient_mrn}</td>
                      <td className="px-3 py-3">{formatDate(row.visit_date)}</td>
                      <td className="px-3 py-3">{row.doctor_name}</td>
                      <td className="px-3 py-3 uppercase">{row.case_type}</td>
                      <td className="px-3 py-3">
                        <StatusBadge status={row.status} />
                      </td>
                      <td className="px-3 py-3" onClick={(event) => event.stopPropagation()}>
                        <RowActions row={row} onView={() => setSelected(row)} />
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          {/* --- pagination ---------------------------------------------- */}
          <div className="mt-4 flex flex-wrap items-center gap-3">
            <p className="text-sm text-muted-foreground">
              Showing {from} to {to} of {total} records
            </p>
            <div className="flex-1" />
            <nav className="flex items-center gap-1" aria-label="Pagination">
              <button
                type="button"
                onClick={() => setPage((current) => Math.max(0, current - 1))}
                disabled={page === 0}
                aria-label="Previous page"
                className="flex size-8 items-center justify-center rounded-lg border bg-card text-muted-foreground transition-colors hover:bg-accent disabled:opacity-40"
              >
                &lsaquo;
              </button>
              {pageButtons.map((entry, index) =>
                entry === "gap" ? (
                  <span key={`gap-${index}`} className="px-1 text-muted-foreground">
                    ...
                  </span>
                ) : (
                  <button
                    key={entry}
                    type="button"
                    onClick={() => setPage(entry)}
                    aria-current={entry === page ? "page" : undefined}
                    className={cn(
                      "flex size-8 items-center justify-center rounded-lg border text-sm transition-colors",
                      entry === page
                        ? "border-primary bg-primary font-medium text-primary-foreground"
                        : "bg-card text-muted-foreground hover:bg-accent",
                    )}
                  >
                    {entry + 1}
                  </button>
                ),
              )}
              <button
                type="button"
                onClick={() => setPage((current) => Math.min(pageCount - 1, current + 1))}
                disabled={page >= pageCount - 1}
                aria-label="Next page"
                className="flex size-8 items-center justify-center rounded-lg border bg-card text-muted-foreground transition-colors hover:bg-accent disabled:opacity-40"
              >
                &rsaquo;
              </button>
            </nav>
          </div>
        </div>
      </div>

      {selected && (
        <div className="w-full shrink-0 xl:sticky xl:top-20 xl:h-[calc(100dvh-7rem)] xl:w-[400px]">
          <CasepaperDetailPanel row={selected} onClose={() => setSelected(null)} />
        </div>
      )}
    </div>
  );
}

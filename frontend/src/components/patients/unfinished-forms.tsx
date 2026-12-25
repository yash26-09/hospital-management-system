"use client";

/**
 * Draft forms across every patient, newest first.
 *
 * The only place staff can find half-filled work without opening patients one
 * by one. Renders nothing when there is none, so a tidy clinic sees no clutter.
 */

import * as React from "react";
import Link from "next/link";
import { CircleAlert } from "lucide-react";

import { Button } from "@/components/ui/button";
import { api, type CasepaperRow } from "@/lib/api";
import { formatDate } from "@/lib/utils";

const COLLAPSED = 5;
/** The API's page-size limit. */
const EXPANDED = 100;

export function UnfinishedForms() {
  const [rows, setRows] = React.useState<CasepaperRow[]>([]);
  const [total, setTotal] = React.useState(0);
  const [expanded, setExpanded] = React.useState(false);
  const [failed, setFailed] = React.useState(false);

  React.useEffect(() => {
    api
      .listCasepapers({ status: "draft", limit: expanded ? EXPANDED : COLLAPSED })
      .then((page) => {
        setRows(page.items);
        setTotal(page.total);
        setFailed(false);
      })
      .catch(() => setFailed(true));
  }, [expanded]);

  if (failed) {
    return (
      <p role="alert" className="text-sm font-medium text-destructive">
        Could not load the unfinished forms.
      </p>
    );
  }
  if (total === 0) return null;

  const shown = expanded ? rows : rows.slice(0, COLLAPSED);

  return (
    <section className="rounded-2xl border bg-card" aria-labelledby="unfinished-forms">
      <header className="flex items-center gap-2 border-b px-4 py-3">
        <CircleAlert className="size-4 text-[var(--status-draft-fg)]" aria-hidden />
        <h2 id="unfinished-forms" className="flex-1 text-sm font-semibold">
          Unfinished forms ({total})
        </h2>
        {total > COLLAPSED && (
          <Button variant="ghost" size="sm" onClick={() => setExpanded((open) => !open)}>
            {expanded ? "Show fewer" : "Show all"}
          </Button>
        )}
      </header>
      <ul className="divide-y">
        {shown.map((row) => (
          <li key={row.id}>
            <Link
              href={`/forms/${row.id}`}
              className="flex items-center gap-4 px-4 py-2.5 transition-colors hover:bg-accent/40"
            >
              <span className="min-w-0 flex-1">
                <span className="block truncate text-sm font-medium">{row.patient_name}</span>
                <span className="block truncate text-xs text-muted-foreground">
                  {row.form_title} · {row.ref}
                </span>
              </span>
              <span className="shrink-0 text-xs text-muted-foreground">
                {formatDate(row.visit_date)}
              </span>
            </Link>
          </li>
        ))}
      </ul>
      {expanded && total > rows.length && (
        <p className="border-t px-4 py-2 text-xs text-muted-foreground">
          Showing the newest {rows.length} of {total}.
        </p>
      )}
    </section>
  );
}

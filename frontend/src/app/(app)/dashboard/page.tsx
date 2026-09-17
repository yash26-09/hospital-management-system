"use client";

/**
 * Dashboard - the numbers the front desk needs before opening the ledger.
 *
 * Each tile is a `total` from an existing list endpoint fetched with `limit=1`,
 * so the page costs four small counts rather than pulling any records.
 */

import * as React from "react";
import Link from "next/link";
import { CircleAlert, FileText, Images, Users } from "lucide-react";

import { StatusBadge } from "@/components/ui/status-badge";
import { buttonVariants } from "@/components/ui/button";
import { api, type CasepaperRow } from "@/lib/api";
import { formatDate } from "@/lib/utils";

interface Stats {
  patients: number;
  casepapers: number;
  drafts: number;
  media: number;
}

function Tile({
  icon: Icon,
  label,
  value,
  href,
  tone = "primary",
}: {
  icon: React.ElementType;
  label: string;
  value: number | null;
  href: string;
  tone?: "primary" | "warning";
}) {
  return (
    <Link
      href={href}
      className="rounded-2xl border bg-card p-4 transition-shadow hover:shadow-md"
    >
      <span
        className={
          tone === "warning"
            ? "flex size-10 items-center justify-center rounded-xl bg-[var(--status-draft-bg)] text-[var(--status-draft-fg)]"
            : "flex size-10 items-center justify-center rounded-xl bg-primary-soft text-primary"
        }
      >
        <Icon className="size-5" />
      </span>
      <p className="mt-3 text-2xl font-bold tabular-nums">{value ?? "—"}</p>
      <p className="text-sm text-muted-foreground">{label}</p>
    </Link>
  );
}

export default function DashboardPage() {
  const [stats, setStats] = React.useState<Stats | null>(null);
  const [recent, setRecent] = React.useState<CasepaperRow[]>([]);

  React.useEffect(() => {
    Promise.all([
      api.listPatients({ limit: 1 }),
      api.listCasepapers({ limit: 5 }),
      api.listCasepapers({ status: "draft", limit: 1 }),
      api.listMedia({ limit: 1 }),
    ])
      .then(([patients, casepapers, drafts, media]) => {
        setStats({
          patients: patients.total,
          casepapers: casepapers.total,
          drafts: drafts.total,
          media: media.total,
        });
        setRecent(casepapers.items);
      })
      .catch(() => undefined);
  }, []);

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Dashboard</h1>
        <p className="text-sm text-muted-foreground">Today at a glance.</p>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Tile icon={Users} label="Patients" value={stats?.patients ?? null} href="/patients" />
        <Tile
          icon={FileText}
          label="Casepapers"
          value={stats?.casepapers ?? null}
          href="/casepapers"
        />
        <Tile
          icon={CircleAlert}
          label="Drafts to finish"
          value={stats?.drafts ?? null}
          href="/casepapers"
          tone="warning"
        />
        <Tile icon={Images} label="Media files" value={stats?.media ?? null} href="/media-library" />
      </div>

      <section className="rounded-2xl border bg-card">
        <header className="flex items-center gap-3 border-b px-4 py-3">
          <h2 className="flex-1 text-sm font-semibold">Recent casepapers</h2>
          <Link
            href="/casepapers"
            className={buttonVariants({ variant: "ghost", size: "sm" })}
          >
            View ledger
          </Link>
        </header>
        {recent.length === 0 ? (
          <p className="px-4 py-8 text-center text-sm text-muted-foreground">
            No casepapers yet.
          </p>
        ) : (
          <ul className="divide-y">
            {recent.map((row) => (
              <li key={row.id}>
                <Link
                  href={`/forms/${row.id}`}
                  className="flex items-center gap-3 px-4 py-3 transition-colors hover:bg-accent/40"
                >
                  <span className="w-32 shrink-0 text-sm font-medium text-primary">{row.ref}</span>
                  <span className="min-w-0 flex-1 truncate text-sm">{row.patient_name}</span>
                  <span className="hidden text-xs text-muted-foreground sm:inline">
                    {formatDate(row.visit_date)}
                  </span>
                  <StatusBadge status={row.status} />
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

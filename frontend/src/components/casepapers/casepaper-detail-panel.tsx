"use client";

/**
 * The right-hand Casepaper Details panel.
 *
 * Opens from a ledger row and pulls the full record on demand - the ledger query
 * deliberately never ships `data`, so nothing here is loaded until a row is
 * actually selected.
 */

import * as React from "react";
import Link from "next/link";
import {
  ClipboardList,
  Download,
  FileText,
  Film,
  ImageIcon,
  Pencil,
  Printer,
  Share2,
  UserRound,
  X,
} from "lucide-react";

import { StatusBadge } from "@/components/ui/status-badge";
import { Tabs } from "@/components/ui/tabs";
import { buttonVariants } from "@/components/ui/button";
import {
  api,
  tokens,
  type CasepaperHistoryEntry,
  type CasepaperRow,
  type FormInstance,
  type MediaAsset,
  type Patient,
} from "@/lib/api";
import { formatBytes, formatDate, formatDateTime } from "@/lib/utils";

type TabValue = "overview" | "documents" | "images" | "videos" | "history";

function Card({
  icon: Icon,
  title,
  action,
  children,
}: {
  icon: React.ElementType;
  title: string;
  action?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <section className="rounded-xl border bg-card">
      <header className="flex items-center gap-2 border-b px-3.5 py-2.5">
        <Icon className="size-4 text-primary" />
        <h3 className="flex-1 text-sm font-semibold">{title}</h3>
        {action}
      </header>
      <div className="p-3.5">{children}</div>
    </section>
  );
}

function Row({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex gap-3 py-1.5 text-sm">
      <dt className="w-28 shrink-0 text-muted-foreground">{label}</dt>
      <dd className="min-w-0 flex-1 break-words">{value || "—"}</dd>
    </div>
  );
}

async function openSigned(assetId: string, mode: "view" | "download") {
  const signed =
    mode === "view" ? await api.mediaViewUrl(assetId) : await api.mediaDownloadUrl(assetId);
  window.open(signed.url, "_blank", "noopener,noreferrer");
}

function MediaTile({ asset }: { asset: MediaAsset }) {
  return (
    <button
      type="button"
      onClick={() => openSigned(asset.id, "view")}
      className="group relative overflow-hidden rounded-lg border bg-muted"
      title={asset.original_filename}
    >
      <span className="flex aspect-square items-center justify-center">
        {asset.thumbnail_url ? (
          // Presigned thumbnails rotate their signature; next/image would miss
          // cache on every request and proxy each one through the Next server.
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={asset.thumbnail_url}
            alt={asset.caption ?? asset.original_filename}
            loading="lazy"
            className="size-full object-cover"
          />
        ) : asset.kind === "video" ? (
          <Film className="size-6 text-muted-foreground" />
        ) : (
          <ImageIcon className="size-6 text-muted-foreground" />
        )}
      </span>
    </button>
  );
}

function DocumentRow({ asset }: { asset: MediaAsset }) {
  return (
    <li className="flex items-center gap-2.5 py-1.5">
      <FileText className="size-4 shrink-0 text-destructive" />
      <button
        type="button"
        onClick={() => openSigned(asset.id, "view")}
        className="min-w-0 flex-1 truncate text-left text-sm hover:underline"
      >
        {asset.original_filename}
      </button>
      <span className="shrink-0 text-xs text-muted-foreground">
        {formatBytes(asset.size_bytes)}
      </span>
      <button
        type="button"
        onClick={() => openSigned(asset.id, "download")}
        aria-label={`Download ${asset.original_filename}`}
        className="shrink-0 rounded p-1 text-primary transition-colors hover:bg-accent"
      >
        <Download className="size-4" />
      </button>
    </li>
  );
}

function EmptyNote({ children }: { children: React.ReactNode }) {
  return <p className="py-6 text-center text-sm text-muted-foreground">{children}</p>;
}

export function CasepaperDetailPanel({
  row,
  onClose,
}: {
  row: CasepaperRow;
  onClose: () => void;
}) {
  const [tab, setTab] = React.useState<TabValue>("overview");
  const [instance, setInstance] = React.useState<FormInstance | null>(null);
  const [patient, setPatient] = React.useState<Patient | null>(null);
  const [media, setMedia] = React.useState<MediaAsset[]>([]);
  const [history, setHistory] = React.useState<CasepaperHistoryEntry[] | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [copied, setCopied] = React.useState(false);

  React.useEffect(() => {
    let cancelled = false;
    setInstance(null);
    setPatient(null);
    setMedia([]);
    setHistory(null);
    setTab("overview");
    setError(null);

    // Fired together - the panel should not wait on three sequential round trips.
    Promise.all([
      api.getFormInstance(row.id),
      api.getPatient(row.patient_id),
      api.listMedia({ patient_id: row.patient_id, limit: 100 }),
    ])
      .then(([instanceResult, patientResult, mediaPage]) => {
        if (cancelled) return;
        setInstance(instanceResult);
        setPatient(patientResult);
        setMedia(mediaPage.items);
      })
      .catch(() => !cancelled && setError("Could not load this casepaper"));

    return () => {
      cancelled = true;
    };
  }, [row.id, row.patient_id]);

  // History is a separate query, so only pay for it when the tab is opened.
  React.useEffect(() => {
    if (tab !== "history" || history !== null) return;
    api
      .casepaperHistory(row.id)
      .then(setHistory)
      .catch(() => setHistory([]));
  }, [tab, history, row.id]);

  // Media attaches to consent forms, never to the case paper itself. So for a
  // consent, show what is attached to THIS form; for anything else (an OPD
  // sheet has none of its own) show the patient's media, and say so - before,
  // it showed the patient's media under labels that implied it was this sheet's.
  const scopedToThisForm = Boolean(instance?.unlocks_media);
  const shown = scopedToThisForm
    ? media.filter((asset) => asset.form_instance_id === row.id)
    : media;
  const scopeNote = scopedToThisForm
    ? "Attached to this consent."
    : "From all of this patient's consents - not specific to this casepaper.";
  const documents = shown.filter((asset) => asset.kind === "document");
  const images = shown.filter((asset) => asset.kind === "image");
  const videos = shown.filter((asset) => asset.kind === "video");

  const openPdf = async () => {
    const response = await fetch(api.formInstancePdfUrl(row.id), {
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

  const share = async () => {
    try {
      await navigator.clipboard.writeText(`${window.location.origin}/forms/${row.id}`);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setError("Could not copy the link");
    }
  };

  const remarks =
    (instance?.data?.advice as string) || (instance?.data?.chief_complaint as string) || "";

  return (
    <aside className="flex h-full min-h-0 flex-col rounded-xl border bg-card">
      <header className="flex items-center gap-2 border-b px-4 py-3">
        <h2 className="flex-1 text-sm font-semibold">Casepaper Details</h2>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close details"
          className="rounded p-1 text-muted-foreground transition-colors hover:bg-accent"
        >
          <X className="size-4" />
        </button>
      </header>

      <div className="border-b bg-primary-soft/50 px-4 py-3">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-semibold text-primary-strong">{row.ref}</span>
          <StatusBadge status={row.status} />
        </div>
        <p className="mt-1 text-xs text-muted-foreground">
          Created: {formatDateTime(row.created_at)} | Updated: {formatDate(row.updated_at)}
        </p>
      </div>

      <Tabs
        className="px-2"
        value={tab}
        onChange={setTab}
        tabs={[
          { value: "overview", label: "Overview" },
          { value: "documents", label: "Documents", count: documents.length },
          { value: "images", label: "Images", count: images.length },
          { value: "videos", label: "Videos", count: videos.length },
          { value: "history", label: "History" },
        ]}
      />

      <div className="thin-scroll min-h-0 flex-1 space-y-3 overflow-y-auto p-3.5">
        {error && (
          <p role="alert" className="text-sm font-medium text-destructive">
            {error}
          </p>
        )}

        {tab === "overview" && (
          <>
            <Card
              icon={UserRound}
              title="Patient Information"
              action={
                <Link
                  href={`/patients/${row.patient_id}`}
                  className="flex items-center gap-1 rounded-md border px-2 py-1 text-xs text-primary transition-colors hover:bg-accent"
                >
                  <Pencil className="size-3" />
                  Edit
                </Link>
              }
            >
              <dl>
                <Row label="Name" value={row.patient_name} />
                <Row label="Patient ID" value={row.patient_mrn} />
                <Row
                  label="Age / Gender"
                  value={
                    patient
                      ? [
                          patient.age_years ? `${patient.age_years} Years` : null,
                          patient.sex
                            ? patient.sex.charAt(0).toUpperCase() + patient.sex.slice(1)
                            : null,
                        ]
                          .filter(Boolean)
                          .join(" / ")
                      : ""
                  }
                />
                <Row label="Contact" value={patient?.phone} />
                <Row label="Address" value={patient?.address} />
              </dl>
            </Card>

            <Card icon={ClipboardList} title="Case Information">
              <dl>
                <Row label="Visit Date" value={formatDate(row.visit_date)} />
                <Row label="Doctor" value={row.doctor_name} />
                <Row label="Case Type" value={row.form_title} />
                <Row label="Status" value={<StatusBadge status={row.status} />} />
                <Row label="Remarks" value={remarks} />
              </dl>
            </Card>

            <Card
              icon={FileText}
              title={scopedToThisForm ? "Documents" : "Patient Documents"}
              action={
                documents.length > 3 ? (
                  <button
                    type="button"
                    onClick={() => setTab("documents")}
                    className="text-xs text-primary hover:underline"
                  >
                    View All
                  </button>
                ) : undefined
              }
            >
              {documents.length === 0 ? (
                <p className="text-sm text-muted-foreground">
                  No documents uploaded. Use Download PDF below for the filled casepaper.
                </p>
              ) : (
                <ul className="divide-y">
                  <li className="pb-1.5 text-xs text-muted-foreground">{scopeNote}</li>
                  {documents.slice(0, 3).map((asset) => (
                    <DocumentRow key={asset.id} asset={asset} />
                  ))}
                </ul>
              )}
            </Card>

            <Card
              icon={ImageIcon}
              title={scopedToThisForm ? "Consent Media" : "Patient Media"}
              action={
                images.length + videos.length > 3 ? (
                  <button
                    type="button"
                    onClick={() => setTab("images")}
                    className="text-xs text-primary hover:underline"
                  >
                    View All
                  </button>
                ) : undefined
              }
            >
              {images.length + videos.length === 0 ? (
                <p className="text-sm text-muted-foreground">
                  No images or videos. These unlock from a signed photo/video consent.
                </p>
              ) : (
                <>
                  <p className="mb-2 text-xs text-muted-foreground">{scopeNote}</p>
                  <div className="grid grid-cols-3 gap-2">
                    {[...images, ...videos].slice(0, 3).map((asset) => (
                      <MediaTile key={asset.id} asset={asset} />
                    ))}
                  </div>
                </>
              )}
            </Card>

            <Card icon={Share2} title="Quick Actions">
              <div className="grid grid-cols-2 gap-2">
                <Link
                  href={`/forms/${row.id}`}
                  className={buttonVariants({ variant: "outline", size: "sm", className: "gap-1.5" })}
                >
                  <Pencil className="size-3.5" />
                  Edit
                </Link>
                <button
                  type="button"
                  onClick={openPdf}
                  className={buttonVariants({ variant: "outline", size: "sm", className: "gap-1.5" })}
                >
                  <Download className="size-3.5" />
                  Download PDF
                </button>
                <button
                  type="button"
                  onClick={openPdf}
                  className={buttonVariants({ variant: "outline", size: "sm", className: "gap-1.5" })}
                >
                  <Printer className="size-3.5" />
                  Print
                </button>
                <button
                  type="button"
                  onClick={share}
                  className={buttonVariants({ variant: "outline", size: "sm", className: "gap-1.5" })}
                >
                  <Share2 className="size-3.5" />
                  {copied ? "Copied" : "Share"}
                </button>
              </div>
            </Card>
          </>
        )}

        {tab === "documents" &&
          (documents.length === 0 ? (
            <EmptyNote>No documents attached to this patient.</EmptyNote>
          ) : (
            <ul className="divide-y rounded-xl border bg-card px-3.5">
              {documents.map((asset) => (
                <DocumentRow key={asset.id} asset={asset} />
              ))}
            </ul>
          ))}

        {tab === "images" &&
          (images.length === 0 ? (
            <EmptyNote>No images yet.</EmptyNote>
          ) : (
            <div className="grid grid-cols-3 gap-2">
              {images.map((asset) => (
                <MediaTile key={asset.id} asset={asset} />
              ))}
            </div>
          ))}

        {tab === "videos" &&
          (videos.length === 0 ? (
            <EmptyNote>No videos yet.</EmptyNote>
          ) : (
            <div className="grid grid-cols-3 gap-2">
              {videos.map((asset) => (
                <MediaTile key={asset.id} asset={asset} />
              ))}
            </div>
          ))}

        {tab === "history" &&
          (history === null ? (
            <EmptyNote>Loading history...</EmptyNote>
          ) : history.length === 0 ? (
            <EmptyNote>No recorded activity.</EmptyNote>
          ) : (
            <ol className="space-y-3">
              {history.map((entry) => (
                <li key={entry.id} className="flex gap-2.5">
                  <span className="mt-1.5 size-2 shrink-0 rounded-full bg-primary" />
                  <div className="min-w-0 flex-1">
                    <p className="text-sm">
                      <span className="font-medium capitalize">
                        {entry.action.replaceAll("_", " ")}
                      </span>
                      <span className="text-muted-foreground">
                        {" "}
                        · {entry.entity_type.replaceAll("_", " ")}
                      </span>
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {entry.actor_name || entry.actor_email || "System"} ·{" "}
                      {formatDateTime(entry.created_at)}
                    </p>
                  </div>
                </li>
              ))}
            </ol>
          ))}

        {!instance && !error && tab === "overview" && (
          <p className="text-center text-xs text-muted-foreground">Loading record...</p>
        )}
      </div>
    </aside>
  );
}

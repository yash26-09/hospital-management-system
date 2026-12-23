"use client";

/**
 * The media-attachment field.
 *
 * This is the direct link between "sign this consent" and "unlock media upload":
 * the field stays locked until the consent form has been saved AND a signature
 * has been entered. The backend enforces the same rule - `/media/upload-init`
 * refuses a form whose schema is not flagged `unlocks_media`.
 *
 * Files go straight from the browser to R2 via a presigned URL; nothing is
 * proxied through the API, so a 300 MB delivery video does not tie up a worker.
 */

import * as React from "react";
import { Download, FileText, Lock, Upload, X } from "lucide-react";
import { useController, useFormContext, useWatch } from "react-hook-form";

import { useFormEngineContext } from "@/components/form-engine/context";
import { useFormLanguage } from "@/components/form-engine/language";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { api, type MediaAsset } from "@/lib/api";
import { acceptAttribute, uploadFile } from "@/lib/upload";
import { cn, formatBytes } from "@/lib/utils";
import { labelOf, type FormField } from "@/types/form-schema";

interface PendingUpload {
  id: string;
  name: string;
  percent: number;
  error?: string;
}

function LockedNotice({ reason }: { reason: string }) {
  return (
    <div className="flex items-start gap-2.5 rounded-md border border-dashed bg-muted/40 p-4 text-sm text-muted-foreground">
      <Lock className="mt-0.5 size-4 shrink-0" />
      <span>{reason}</span>
    </div>
  );
}

function AssetTile({ asset, onRemove }: { asset: MediaAsset; onRemove: () => void }) {
  const [busy, setBusy] = React.useState(false);

  const open = async (mode: "view" | "download") => {
    setBusy(true);
    try {
      const signed =
        mode === "view" ? await api.mediaViewUrl(asset.id) : await api.mediaDownloadUrl(asset.id);
      window.open(signed.url, "_blank", "noopener,noreferrer");
    } finally {
      setBusy(false);
    }
  };

  return (
    <li className="group relative overflow-hidden rounded-md border bg-card">
      <button
        type="button"
        onClick={() => open("view")}
        disabled={busy}
        className="block w-full text-left"
      >
        <div className="flex aspect-video items-center justify-center bg-muted">
          {asset.thumbnail_url ? (
            // Presigned thumbnail: small by construction, and the URL rotates,
            // so plain <img> beats next/image here.
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src={asset.thumbnail_url}
              alt={asset.caption ?? asset.original_filename}
              loading="lazy"
              className="size-full object-cover"
            />
          ) : (
            <FileText className="size-8 text-muted-foreground" />
          )}
        </div>
        <div className="space-y-0.5 p-2">
          <p className="truncate text-xs font-medium">{asset.original_filename}</p>
          <p className="text-[11px] text-muted-foreground">
            {asset.kind} · {formatBytes(asset.size_bytes)}
            {asset.status !== "ready" && " · processing"}
          </p>
        </div>
      </button>

      <div className="absolute right-1 top-1 flex gap-1 opacity-0 transition-opacity group-hover:opacity-100 focus-within:opacity-100">
        <Button
          type="button"
          size="icon"
          variant="secondary"
          className="size-7"
          aria-label={`Download ${asset.original_filename}`}
          onClick={() => open("download")}
          disabled={busy}
        >
          <Download className="size-3.5" />
        </Button>
        <Button
          type="button"
          size="icon"
          variant="secondary"
          className="size-7"
          aria-label={`Detach ${asset.original_filename}`}
          onClick={onRemove}
        >
          <X className="size-3.5" />
        </Button>
      </div>
    </li>
  );
}

export function MediaField({ field }: { field: FormField }) {
  const { patientId, formInstanceId, readOnly, definition } = useFormEngineContext();
  const { control } = useFormContext();
  const { lang } = useFormLanguage();
  const { field: controlled } = useController({ name: field.name, control });

  const assetIds = React.useMemo(
    () => (Array.isArray(controlled.value) ? (controlled.value as string[]) : []),
    [controlled.value],
  );

  // Any signature on this form counts as the consent being given.
  const signatureNames = React.useMemo(
    () =>
      (definition?.sections ?? [])
        .flatMap((section) => section.fields)
        .filter((entry) => entry.type === "signature")
        .map((entry) => `${entry.name}.name`),
    [definition],
  );
  const signatures = useWatch({ name: signatureNames.length ? signatureNames : ["__never__"] });
  const signed = signatureNames.length
    ? (signatures as unknown[]).some((value) => typeof value === "string" && value.trim())
    : true;

  const [assets, setAssets] = React.useState<MediaAsset[]>([]);
  const [pending, setPending] = React.useState<PendingUpload[]>([]);
  const inputRef = React.useRef<HTMLInputElement>(null);

  // Hydrate the tiles for ids already stored on the form.
  React.useEffect(() => {
    if (!formInstanceId) return;
    let cancelled = false;
    api
      .listMedia({ form_instance_id: formInstanceId, limit: 100 })
      .then((page) => {
        if (!cancelled) setAssets(page.items);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [formInstanceId]);

  const handleFiles = async (files: FileList | null) => {
    if (!files?.length || !formInstanceId) return;

    for (const file of Array.from(files)) {
      const key = `${file.name}-${Date.now()}`;
      setPending((current) => [...current, { id: key, name: file.name, percent: 0 }]);

      try {
        const asset = await uploadFile({
          patientId,
          file,
          formInstanceId,
          fieldName: field.name,
          onProgress: (percent) =>
            setPending((current) =>
              current.map((entry) => (entry.id === key ? { ...entry, percent } : entry)),
            ),
        });
        setAssets((current) => [...current, asset]);
        controlled.onChange([...assetIds, asset.id]);
        setPending((current) => current.filter((entry) => entry.id !== key));
      } catch (error) {
        setPending((current) =>
          current.map((entry) =>
            entry.id === key
              ? { ...entry, error: error instanceof Error ? error.message : "Upload failed" }
              : entry,
          ),
        );
      }
    }

    if (inputRef.current) inputRef.current.value = "";
  };

  const detach = (assetId: string) => {
    setAssets((current) => current.filter((asset) => asset.id !== assetId));
    controlled.onChange(assetIds.filter((id) => id !== assetId));
  };

  const locked = !formInstanceId || !signed;

  return (
    <div className="col-span-1 space-y-2 sm:col-span-12">
      <Label>
        {labelOf(field, lang)}
        {field.required && <span className="ml-1 text-destructive">*</span>}
      </Label>

      {locked ? (
        <LockedNotice
          reason={
            !formInstanceId
              ? "Save this consent form once to enable uploads - files are attached to the saved record."
              : "Enter the patient or guardian signature above to unlock photo and video upload."
          }
        />
      ) : (
        <>
          <input
            ref={inputRef}
            type="file"
            multiple={field.multiple !== false}
            accept={acceptAttribute(field.accept)}
            className="sr-only"
            onChange={(event) => handleFiles(event.target.files)}
          />
          <Button
            type="button"
            variant="outline"
            onClick={() => inputRef.current?.click()}
            disabled={readOnly}
          >
            <Upload />
            Add photos or video
          </Button>
        </>
      )}

      {pending.length > 0 && (
        <ul className="space-y-1.5">
          {pending.map((entry) => (
            <li key={entry.id} className="text-xs">
              <div className="flex justify-between gap-2">
                <span className="truncate">{entry.name}</span>
                <span className={cn(entry.error ? "text-destructive" : "text-muted-foreground")}>
                  {entry.error ?? `${entry.percent}%`}
                </span>
              </div>
              {!entry.error && (
                <div className="mt-1 h-1 overflow-hidden rounded-full bg-muted">
                  <div
                    className="h-full bg-primary transition-[width]"
                    style={{ width: `${entry.percent}%` }}
                  />
                </div>
              )}
            </li>
          ))}
        </ul>
      )}

      {assets.length > 0 && (
        <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
          {assets.map((asset) => (
            <AssetTile key={asset.id} asset={asset} onRemove={() => detach(asset.id)} />
          ))}
        </ul>
      )}

      {field.help && <p className="text-xs text-muted-foreground">{field.help}</p>}
    </div>
  );
}

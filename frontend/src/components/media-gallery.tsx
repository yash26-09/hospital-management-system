"use client";

/**
 * Thumbnail grid with an inline viewer.
 *
 * The grid only ever loads thumbnails. The full file is fetched only when
 * something is opened, and then straight from R2 via a short-lived signed URL:
 * images in an <img>, video in a native <video> (range requests let it seek
 * without downloading the whole file), PDFs in the browser viewer.
 */

import * as React from "react";
import { Download, FileText, Film, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { api, type MediaAsset, type SignedUrl } from "@/lib/api";
import { formatBytes, formatDateTime } from "@/lib/utils";

function Viewer({ asset, onClose }: { asset: MediaAsset; onClose: () => void }) {
  const [signed, setSigned] = React.useState<SignedUrl | null>(null);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    let cancelled = false;
    api
      .mediaViewUrl(asset.id)
      .then((result) => {
        if (!cancelled) setSigned(result);
      })
      .catch(() => setError("Could not open this file"));
    return () => {
      cancelled = true;
    };
  }, [asset.id]);

  React.useEffect(() => {
    const onKey = (event: KeyboardEvent) => event.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const download = async () => {
    const result = await api.mediaDownloadUrl(asset.id);
    window.open(result.url, "_blank", "noopener,noreferrer");
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={asset.original_filename}
      className="fixed inset-0 z-50 flex flex-col bg-black/85 p-4"
      onClick={onClose}
    >
      <div className="flex items-center gap-3 text-sm text-white">
        <span className="truncate">{asset.original_filename}</span>
        <div className="flex-1" />
        <Button size="sm" variant="secondary" onClick={(event) => { event.stopPropagation(); void download(); }}>
          <Download />
          Download
        </Button>
        <Button size="icon" variant="secondary" onClick={onClose} aria-label="Close">
          <X />
        </Button>
      </div>

      <div
        className="flex min-h-0 flex-1 items-center justify-center pt-4"
        onClick={(event) => event.stopPropagation()}
      >
        {error && <p className="text-white">{error}</p>}
        {!signed && !error && <p className="text-white/70">Opening...</p>}
        {signed && asset.kind === "image" && (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={signed.url} alt={asset.caption ?? asset.original_filename} className="max-h-full max-w-full object-contain" />
        )}
        {signed && asset.kind === "video" && (
          <video src={signed.url} controls playsInline preload="metadata" className="max-h-full max-w-full" />
        )}
        {signed && asset.kind === "audio" && <audio src={signed.url} controls className="w-full max-w-lg" />}
        {signed && asset.kind === "document" && (
          <iframe src={signed.url} title={asset.original_filename} className="size-full rounded bg-white" />
        )}
      </div>
    </div>
  );
}

export function MediaGallery({ assets }: { assets: MediaAsset[] }) {
  const [open, setOpen] = React.useState<MediaAsset | null>(null);

  if (assets.length === 0) {
    return <p className="text-sm text-muted-foreground">No images or videos uploaded yet.</p>;
  }

  return (
    <>
      <ul className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-6">
        {assets.map((asset) => (
          <li key={asset.id}>
            <button
              type="button"
              onClick={() => setOpen(asset)}
              className="block w-full overflow-hidden rounded-md border bg-card text-left transition-shadow hover:shadow-md"
            >
              <div className="flex aspect-square items-center justify-center bg-muted">
                {asset.thumbnail_url ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={asset.thumbnail_url}
                    alt={asset.caption ?? asset.original_filename}
                    loading="lazy"
                    className="size-full object-cover"
                  />
                ) : asset.kind === "video" ? (
                  <Film className="size-7 text-muted-foreground" />
                ) : (
                  <FileText className="size-7 text-muted-foreground" />
                )}
              </div>
              <div className="space-y-0.5 p-2">
                <p className="truncate text-xs font-medium">{asset.original_filename}</p>
                <p className="text-[11px] text-muted-foreground">
                  {formatBytes(asset.size_bytes)} · {formatDateTime(asset.created_at)}
                </p>
              </div>
            </button>
          </li>
        ))}
      </ul>

      {open && <Viewer asset={open} onClose={() => setOpen(null)} />}
    </>
  );
}

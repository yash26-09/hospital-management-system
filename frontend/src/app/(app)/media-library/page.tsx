"use client";

/** Every consent image, video and document in the clinic, newest first. */

import * as React from "react";
import { Images } from "lucide-react";

import { MediaGallery } from "@/components/media-gallery";
import { api, type MediaAsset } from "@/lib/api";

export default function MediaLibraryPage() {
  const [assets, setAssets] = React.useState<MediaAsset[]>([]);
  const [total, setTotal] = React.useState(0);
  const [loading, setLoading] = React.useState(true);

  React.useEffect(() => {
    api
      .listMedia({ limit: 100 })
      .then((page) => {
        setAssets(page.items);
        setTotal(page.total);
      })
      .catch(() => undefined)
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-4">
      <div className="flex items-start gap-3">
        <span className="flex size-11 items-center justify-center rounded-xl bg-primary-soft text-primary">
          <Images className="size-5" />
        </span>
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Media Library</h1>
          <p className="text-sm text-muted-foreground">
            {total} file{total === 1 ? "" : "s"}. Thumbnails only until something is opened.
          </p>
        </div>
      </div>

      <div className="rounded-2xl border bg-card p-4 sm:p-5">
        {loading ? (
          <p className="text-sm text-muted-foreground">Loading media...</p>
        ) : (
          <MediaGallery assets={assets} />
        )}
      </div>
    </div>
  );
}

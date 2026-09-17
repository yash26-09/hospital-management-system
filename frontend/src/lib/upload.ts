/**
 * Direct-to-R2 uploads. The file bytes never touch the FastAPI server.
 *
 *   1. POST /media/upload-init      -> presigned PUT, or per-part URLs for big videos
 *   2. PUT straight to R2           (XHR, so we get real progress events)
 *   3. POST /media/{id}/complete    -> server verifies and queues the thumbnail
 */

import { apiFetch, type MediaAsset } from "@/lib/api";

export interface UploadInitResponse {
  media_asset_id: string;
  storage_key: string;
  multipart: boolean;
  expires_in: number;
  url?: string | null;
  method: string;
  headers: Record<string, string>;
  upload_id?: string | null;
  part_size_bytes?: number | null;
  part_urls: Array<{ part_number: number; url: string }>;
}

export interface UploadHandle {
  /** 0-100 */
  progress: number;
  abort: () => void;
}

export interface UploadOptions {
  patientId: string;
  file: File;
  formInstanceId?: string;
  fieldName?: string;
  caption?: string;
  onProgress?: (percent: number) => void;
  signal?: AbortSignal;
}

/** PUT one blob to a presigned URL with progress. `fetch` has no upload progress. */
function putWithProgress(
  url: string,
  body: Blob,
  headers: Record<string, string>,
  onProgress?: (loaded: number) => void,
  signal?: AbortSignal,
): Promise<{ etag: string }> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("PUT", url, true);
    for (const [key, value] of Object.entries(headers)) xhr.setRequestHeader(key, value);

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) onProgress?.(event.loaded);
    };
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        // R2 returns the part ETag here; multipart completion needs it.
        resolve({ etag: (xhr.getResponseHeader("ETag") ?? "").replaceAll('"', "") });
      } else {
        reject(new Error(`Storage rejected the upload (${xhr.status})`));
      }
    };
    xhr.onerror = () => reject(new Error("Network error while uploading"));
    xhr.onabort = () => reject(new DOMException("Upload cancelled", "AbortError"));

    signal?.addEventListener("abort", () => xhr.abort(), { once: true });
    xhr.send(body);
  });
}

export async function uploadFile(options: UploadOptions): Promise<MediaAsset> {
  const { patientId, file, formInstanceId, fieldName, caption, onProgress, signal } = options;

  const init = await apiFetch<UploadInitResponse>("/media/upload-init", {
    method: "POST",
    body: {
      patient_id: patientId,
      filename: file.name,
      content_type: file.type || "application/octet-stream",
      size_bytes: file.size,
      form_instance_id: formInstanceId,
      field_name: fieldName,
      caption,
    },
  });

  const parts: Array<{ part_number: number; etag: string }> = [];

  if (init.multipart) {
    const partSize = init.part_size_bytes ?? 16 * 1024 * 1024;
    const uploadedPerPart = new Map<number, number>();

    // Sequential on purpose: clinic uplinks are thin, and parallel parts make a
    // single large video slower and far more likely to time out.
    for (const part of init.part_urls) {
      const start = (part.part_number - 1) * partSize;
      const chunk = file.slice(start, Math.min(start + partSize, file.size));
      const { etag } = await putWithProgress(
        part.url,
        chunk,
        {},
        (loaded) => {
          uploadedPerPart.set(part.part_number, loaded);
          const total = [...uploadedPerPart.values()].reduce((a, b) => a + b, 0);
          onProgress?.(Math.round((total / file.size) * 100));
        },
        signal,
      );
      if (!etag) throw new Error(`Storage did not return an ETag for part ${part.part_number}`);
      parts.push({ part_number: part.part_number, etag });
    }
  } else {
    await putWithProgress(
      init.url!,
      file,
      init.headers,
      (loaded) => onProgress?.(Math.round((loaded / file.size) * 100)),
      signal,
    );
  }

  onProgress?.(100);

  return apiFetch<MediaAsset>(`/media/${init.media_asset_id}/complete`, {
    method: "POST",
    body: { parts, size_bytes: file.size },
  });
}

export function acceptAttribute(kinds?: Array<"image" | "video" | "document" | "audio"> | null): string {
  if (!kinds?.length) return "image/*,video/*,application/pdf";
  return kinds
    .map((kind) =>
      kind === "document" ? "application/pdf" : kind === "audio" ? "audio/*" : `${kind}/*`,
    )
    .join(",");
}

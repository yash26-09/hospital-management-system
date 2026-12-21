"""Cloudflare R2 (S3-compatible) access.

Bytes never pass through FastAPI. Every upload and every view/download is a
presigned URL the browser talks to directly.

``generate_presigned_url`` is a local signing computation with no network I/O,
so calling boto3's sync client from an async route is safe here. Any call that
*does* hit the network (multipart create/complete/abort, head_object) is pushed
to a worker thread with ``anyio.to_thread``.
"""

from __future__ import annotations

import mimetypes
import re
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import lru_cache
from typing import Any

import boto3
from anyio import to_thread
from botocore.client import Config

from app.core.config import settings
from app.models.enums import MediaKind

_SAFE_FILENAME = re.compile(r"[^A-Za-z0-9._-]+")

IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/heic", "image/heif", "image/gif"}
VIDEO_TYPES = {"video/mp4", "video/quicktime", "video/webm", "video/x-matroska", "video/3gpp"}
DOCUMENT_TYPES = {"application/pdf"}
AUDIO_TYPES = {"audio/mpeg", "audio/mp4", "audio/aac", "audio/wav", "audio/webm"}

ALLOWED_CONTENT_TYPES = IMAGE_TYPES | VIDEO_TYPES | DOCUMENT_TYPES | AUDIO_TYPES


class StorageError(RuntimeError):
    pass


def ensure_configured() -> None:
    """Fail loudly and usefully when R2 credentials are missing.

    Without this, boto3 builds an endpoint of `https://.r2.cloudflarestorage.com`
    and the route 500s with a stack trace instead of telling you what to set.
    """
    missing = [
        name
        for name, value in (
            ("R2_ACCOUNT_ID", settings.R2_ACCOUNT_ID),
            ("R2_ACCESS_KEY_ID", settings.R2_ACCESS_KEY_ID),
            ("R2_SECRET_ACCESS_KEY", settings.R2_SECRET_ACCESS_KEY),
            ("R2_BUCKET", settings.R2_BUCKET),
        )
        if not value
    ]
    if missing:
        raise StorageError(
            "Cloudflare R2 is not configured; set "
            + ", ".join(missing)
            + " in backend/.env. Media upload, view and download need a real R2 bucket."
        )


@lru_cache
def get_s3_client():
    return boto3.client(
        "s3",
        endpoint_url=settings.r2_endpoint_url,
        aws_access_key_id=settings.R2_ACCESS_KEY_ID,
        aws_secret_access_key=settings.R2_SECRET_ACCESS_KEY,
        region_name=settings.R2_REGION,
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
    )


def kind_for_content_type(content_type: str) -> MediaKind:
    if content_type in IMAGE_TYPES:
        return MediaKind.image
    if content_type in VIDEO_TYPES:
        return MediaKind.video
    if content_type in AUDIO_TYPES:
        return MediaKind.audio
    return MediaKind.document


def sanitize_filename(filename: str) -> str:
    name = _SAFE_FILENAME.sub("_", filename.strip())[:180]
    return name or "file"


def build_storage_key(patient_id: uuid.UUID, filename: str, *, prefix: str = "media") -> str:
    """Date-partitioned so a bucket listing stays navigable by hand if we ever need it."""
    stamp = datetime.now(UTC).strftime("%Y/%m")
    return f"{prefix}/{patient_id}/{stamp}/{uuid.uuid4().hex}-{sanitize_filename(filename)}"


def thumbnail_key_for(storage_key: str) -> str:
    return f"thumbs/{storage_key.split('/', 1)[1].rsplit('.', 1)[0]}.jpg"


@dataclass(slots=True)
class PresignedUpload:
    url: str
    method: str
    headers: dict[str, str]
    storage_key: str
    expires_in: int
    multipart: bool = False
    upload_id: str | None = None
    part_urls: list[dict[str, Any]] | None = None


def presign_put(
    storage_key: str, content_type: str, *, expires_in: int | None = None
) -> PresignedUpload:
    """Single-shot PUT upload. Used for images, PDFs and small videos."""
    expires = expires_in or settings.PRESIGN_UPLOAD_EXPIRY_SECONDS
    url = get_s3_client().generate_presigned_url(
        "put_object",
        Params={"Bucket": settings.R2_BUCKET, "Key": storage_key, "ContentType": content_type},
        ExpiresIn=expires,
        HttpMethod="PUT",
    )
    return PresignedUpload(
        url=url,
        method="PUT",
        headers={"Content-Type": content_type},
        storage_key=storage_key,
        expires_in=expires,
    )


async def presign_multipart(
    storage_key: str, content_type: str, part_count: int, *, expires_in: int | None = None
) -> PresignedUpload:
    """Multipart upload for large videos - the browser uploads and retries per part."""
    expires = expires_in or settings.PRESIGN_UPLOAD_EXPIRY_SECONDS
    client = get_s3_client()

    def _create() -> str:
        response = client.create_multipart_upload(
            Bucket=settings.R2_BUCKET, Key=storage_key, ContentType=content_type
        )
        return response["UploadId"]

    upload_id = await to_thread.run_sync(_create)

    part_urls = [
        {
            "part_number": part_number,
            "url": client.generate_presigned_url(
                "upload_part",
                Params={
                    "Bucket": settings.R2_BUCKET,
                    "Key": storage_key,
                    "UploadId": upload_id,
                    "PartNumber": part_number,
                },
                ExpiresIn=expires,
                HttpMethod="PUT",
            ),
        }
        for part_number in range(1, part_count + 1)
    ]

    return PresignedUpload(
        url="",
        method="PUT",
        headers={},
        storage_key=storage_key,
        expires_in=expires,
        multipart=True,
        upload_id=upload_id,
        part_urls=part_urls,
    )


async def complete_multipart(storage_key: str, upload_id: str, parts: list[dict[str, Any]]) -> None:
    client = get_s3_client()
    ordered = sorted(parts, key=lambda p: p["part_number"])

    def _complete() -> None:
        client.complete_multipart_upload(
            Bucket=settings.R2_BUCKET,
            Key=storage_key,
            UploadId=upload_id,
            MultipartUpload={
                "Parts": [{"ETag": p["etag"], "PartNumber": p["part_number"]} for p in ordered]
            },
        )

    await to_thread.run_sync(_complete)


async def abort_multipart(storage_key: str, upload_id: str) -> None:
    client = get_s3_client()

    def _abort() -> None:
        client.abort_multipart_upload(
            Bucket=settings.R2_BUCKET, Key=storage_key, UploadId=upload_id
        )

    await to_thread.run_sync(_abort)


def presign_get(
    storage_key: str,
    *,
    expires_in: int | None = None,
    download_filename: str | None = None,
    content_type: str | None = None,
) -> str:
    """Short-lived GET URL.

    Passing ``download_filename`` forces a download; omitting it lets the browser
    render inline (PDF viewer, ``<img>``, ``<video>`` with range requests).
    """
    expires = expires_in or settings.PRESIGN_VIEW_EXPIRY_SECONDS
    params: dict[str, Any] = {"Bucket": settings.R2_BUCKET, "Key": storage_key}
    if download_filename:
        safe = sanitize_filename(download_filename)
        params["ResponseContentDisposition"] = f'attachment; filename="{safe}"'
    else:
        params["ResponseContentDisposition"] = "inline"
    if content_type:
        params["ResponseContentType"] = content_type
    return get_s3_client().generate_presigned_url(
        "get_object", Params=params, ExpiresIn=expires, HttpMethod="GET"
    )


async def head_object(storage_key: str) -> dict[str, Any] | None:
    client = get_s3_client()

    def _head() -> dict[str, Any] | None:
        try:
            return client.head_object(Bucket=settings.R2_BUCKET, Key=storage_key)
        except client.exceptions.ClientError:
            return None

    return await to_thread.run_sync(_head)


async def download_to_path(storage_key: str, path: str) -> None:
    """Stream an object to a local file - only for server-side thumbnailing.

    Streams in chunks, so memory stays flat no matter how large the object is.
    Never used to serve a file to a browser; those go through presigned URLs.
    """
    client = get_s3_client()

    def _download() -> None:
        client.download_file(settings.R2_BUCKET, storage_key, path)

    await to_thread.run_sync(_download)


def bucket_cors_rules(origins: list[str]) -> dict[str, Any]:
    """The CORS policy the browser needs to upload straight to R2.

    - PUT: single-shot uploads and every multipart part.
    - GET/HEAD: inline viewing and `<video>` range requests.
    - ExposeHeaders ETag: multipart completion reads each part's ETag from the
      PUT response; without this the browser hides it and large videos fail.
    """
    return {
        "CORSRules": [
            {
                "AllowedOrigins": origins,
                "AllowedMethods": ["PUT", "GET", "HEAD"],
                "AllowedHeaders": ["Content-Type"],
                "ExposeHeaders": ["ETag"],
                "MaxAgeSeconds": 3600,
            }
        ]
    }


def apply_bucket_cors(origins: list[str]) -> None:
    """One-off setup call (see `python -m app.cli r2-cors`)."""
    ensure_configured()
    get_s3_client().put_bucket_cors(
        Bucket=settings.R2_BUCKET, CORSConfiguration=bucket_cors_rules(origins)
    )


async def upload_bytes(storage_key: str, payload: bytes, content_type: str) -> None:
    client = get_s3_client()

    def _put() -> None:
        client.put_object(
            Bucket=settings.R2_BUCKET, Key=storage_key, Body=payload, ContentType=content_type
        )

    await to_thread.run_sync(_put)


async def delete_object(storage_key: str) -> None:
    client = get_s3_client()

    def _delete() -> None:
        client.delete_object(Bucket=settings.R2_BUCKET, Key=storage_key)

    await to_thread.run_sync(_delete)


def guess_content_type(filename: str, fallback: str = "application/octet-stream") -> str:
    return mimetypes.guess_type(filename)[0] or fallback

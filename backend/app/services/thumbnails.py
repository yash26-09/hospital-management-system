"""Thumbnail generation, run in a BackgroundTask after an upload completes.

File browser screens only ever load these, never the originals. Kept in
BackgroundTasks on purpose - no Celery/Redis until there is evidence of a real
queue (a slow ffmpeg run blocking one worker thread is acceptable at clinic
volume; revisit if upload concurrency grows).

Memory is bounded regardless of upload size (uploads may be up to 2 GB):

- images stream from R2 to a temp file on disk, and JPEGs are decoded at reduced
  scale (`Image.draft`), so a 50 MP photo never sits in RAM at full resolution;
- videos are never downloaded at all - ffmpeg reads one frame straight from a
  short-lived presigned URL using HTTP range requests.

The previous version read the whole object into memory, which would take down
a 512 MB-1 GB server on the first delivery video.
"""

from __future__ import annotations

import asyncio
import io
import logging
import os
import uuid
from tempfile import NamedTemporaryFile

from anyio import to_thread
from PIL import Image, ImageOps
from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import MediaAsset, MediaKind, MediaStatus
from app.services import storage

logger = logging.getLogger(__name__)

THUMB_MAX_EDGE = 480
THUMB_QUALITY = 78
#: Try a frame one second in (skips black lead-in), then the very first frame
#: for clips shorter than that.
VIDEO_FRAME_OFFSETS = ("00:00:01", "00:00:00")
#: ffmpeg must never hang a worker on a stalled network read.
FFMPEG_TIMEOUT_SECONDS = 120
FFMPEG_RW_TIMEOUT_MICROSECONDS = str(30 * 1_000_000)


def _image_thumbnail(path: str) -> tuple[bytes, int, int]:
    """CPU-bound; call through a worker thread."""
    with Image.open(path) as img:
        width, height = img.size
        # EXIF orientations 5-8 are rotated 90 degrees: report what people see.
        if img.getexif().get(0x0112) in {5, 6, 7, 8}:
            width, height = height, width
        # JPEG only: lets libjpeg decode at 1/2, 1/4 or 1/8 scale directly, so
        # memory scales with the thumbnail, not the camera sensor.
        img.draft("RGB", (THUMB_MAX_EDGE * 2, THUMB_MAX_EDGE * 2))
        img = ImageOps.exif_transpose(img)
        img = img.convert("RGB")
        img.thumbnail((THUMB_MAX_EDGE, THUMB_MAX_EDGE), Image.LANCZOS)
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=THUMB_QUALITY, optimize=True)
        return buffer.getvalue(), width, height


async def _video_thumbnail(source: str) -> bytes | None:
    """One frame via ffmpeg. `source` is a URL (or a local path in tests).

    Returns None if ffmpeg is unavailable, fails, or times out.
    """
    with NamedTemporaryFile(suffix=".jpg", delete=False) as out:
        output_path = out.name
    try:
        for offset in VIDEO_FRAME_OFFSETS:
            args = ["ffmpeg", "-y", "-loglevel", "error"]
            if "://" in source:
                args += ["-rw_timeout", FFMPEG_RW_TIMEOUT_MICROSECONDS]
            # -ss before -i seeks by range request instead of decoding from 0.
            args += ["-ss", offset, "-i", source, "-frames:v", "1"]
            # format=yuvj420p: the JPEG encoder rejects 4:4:4, 4:2:2 and 10-bit
            # (iPhone HDR) frames outright, so normalise before encoding.
            args += ["-vf", f"scale={THUMB_MAX_EDGE}:-2,format=yuvj420p", output_path]
            try:
                process = await asyncio.create_subprocess_exec(
                    *args, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE
                )
            except FileNotFoundError:
                logger.warning("ffmpeg not installed - skipping video thumbnail")
                return None
            try:
                _, stderr = await asyncio.wait_for(
                    process.communicate(), timeout=FFMPEG_TIMEOUT_SECONDS
                )
            except TimeoutError:
                process.kill()
                await process.wait()
                logger.warning("ffmpeg thumbnail timed out after %ss", FFMPEG_TIMEOUT_SECONDS)
                return None
            if process.returncode == 0 and os.path.getsize(output_path) > 0:
                with open(output_path, "rb") as handle:
                    return handle.read()
            logger.info("no frame at %s: %s", offset, stderr.decode(errors="replace")[-300:])
        return None
    finally:
        try:
            os.unlink(output_path)
        except OSError:
            pass


async def _thumbnail_for_image(asset: MediaAsset) -> tuple[bytes, int, int]:
    suffix = os.path.splitext(asset.original_filename)[1] or ".img"
    with NamedTemporaryFile(suffix=suffix, delete=False) as handle:
        path = handle.name
    try:
        await storage.download_to_path(asset.storage_key, path)
        return await to_thread.run_sync(_image_thumbnail, path)
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass


async def generate_for_asset(asset_id: uuid.UUID) -> None:
    """Entry point for BackgroundTasks. Owns its own DB session."""
    async with SessionLocal() as db:
        asset = await db.scalar(select(MediaAsset).where(MediaAsset.id == asset_id))
        if asset is None:
            return

        try:
            if asset.kind not in (MediaKind.image, MediaKind.video):
                asset.status = MediaStatus.ready
                await db.commit()
                return

            if asset.kind == MediaKind.image:
                thumb, width, height = await _thumbnail_for_image(asset)
                asset.width, asset.height = width, height
            else:
                url = storage.presign_get(asset.storage_key, content_type=asset.content_type)
                thumb = await _video_thumbnail(url)

            if thumb:
                thumb_key = storage.thumbnail_key_for(asset.storage_key)
                await storage.upload_bytes(thumb_key, thumb, "image/jpeg")
                asset.thumbnail_key = thumb_key

            asset.status = MediaStatus.ready
            await db.commit()
        except Exception:
            logger.exception("thumbnail generation failed for asset %s", asset_id)
            asset.status = MediaStatus.uploaded  # original is fine; only the thumb is missing
            await db.commit()

"""Thumbnail generation, run in a BackgroundTask after an upload completes.

File browser screens only ever load these, never the originals. Kept in
BackgroundTasks on purpose - no Celery/Redis until there is evidence of a real
queue (a slow ffmpeg run blocking one worker thread is acceptable at clinic
volume; revisit if upload concurrency grows).
"""

from __future__ import annotations

import asyncio
import io
import logging
import os
import uuid
from tempfile import NamedTemporaryFile

from PIL import Image, ImageOps
from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import MediaAsset, MediaKind, MediaStatus
from app.services import storage

logger = logging.getLogger(__name__)

THUMB_MAX_EDGE = 480
THUMB_QUALITY = 78
VIDEO_FRAME_AT = "00:00:01"


def _image_thumbnail(payload: bytes) -> tuple[bytes, int, int]:
    with Image.open(io.BytesIO(payload)) as img:
        img = ImageOps.exif_transpose(img)
        width, height = img.size
        img = img.convert("RGB")
        img.thumbnail((THUMB_MAX_EDGE, THUMB_MAX_EDGE), Image.LANCZOS)
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=THUMB_QUALITY, optimize=True)
        return buffer.getvalue(), width, height


async def _video_thumbnail(payload: bytes, suffix: str) -> bytes | None:
    """Single frame via ffmpeg. Returns None if ffmpeg is unavailable or fails."""
    with NamedTemporaryFile(suffix=suffix, delete=False) as source:
        source.write(payload)
        source_path = source.name
    output_path = f"{source_path}.jpg"
    try:
        process = await asyncio.create_subprocess_exec(
            "ffmpeg",
            "-y",
            "-ss",
            VIDEO_FRAME_AT,
            "-i",
            source_path,
            "-frames:v",
            "1",
            "-vf",
            f"scale={THUMB_MAX_EDGE}:-2",
            output_path,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate()
        if process.returncode != 0:
            logger.warning("ffmpeg thumbnail failed: %s", stderr.decode()[-500:])
            return None
        with open(output_path, "rb") as handle:
            return handle.read()
    except FileNotFoundError:
        logger.warning("ffmpeg not installed - skipping video thumbnail")
        return None
    finally:
        for path in (source_path, output_path):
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

            payload = await storage.download_bytes(asset.storage_key)
            asset.size_bytes = asset.size_bytes or len(payload)

            if asset.kind == MediaKind.image:
                thumb, width, height = _image_thumbnail(payload)
                asset.width, asset.height = width, height
            else:
                suffix = (
                    "." + asset.original_filename.rsplit(".", 1)[-1]
                    if "." in asset.original_filename
                    else ".mp4"
                )
                thumb = await _video_thumbnail(payload, suffix)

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

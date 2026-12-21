"""Media upload / view / download.

Every byte moves directly between the browser and R2. FastAPI only signs URLs
and keeps the metadata row in step.

Upload flow:
  1. POST /media/upload-init  -> row in `pending` + presigned PUT (or multipart part URLs)
  2. browser PUTs straight to R2
  3. POST /media/{id}/complete -> row -> `uploaded`, thumbnail queued in the background
"""

from __future__ import annotations

import math
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select

from app.api.deps import ClinicalUser, DbSession, DoctorUser
from app.api.v1.routes.patients import get_patient_or_404
from app.core.config import settings
from app.models import AuditAction, FormInstance, MediaAsset, MediaKind, MediaStatus
from app.schemas.common import Page
from app.schemas.media import (
    MediaAssetOut,
    MediaAssetWithUrls,
    MediaUpdate,
    PartUrl,
    SignedUrlResponse,
    UploadCompleteRequest,
    UploadInitRequest,
    UploadInitResponse,
)
from app.services import audit, storage, thumbnails
from app.services.form_engine import consent_signed, parse_definition

router = APIRouter(prefix="/media", tags=["media"])

MULTIPART_PART_SIZE = 16 * 1024 * 1024  # R2 minimum is 5 MiB for all but the last part


def storage_ready() -> None:
    """Turns a missing-credentials misconfiguration into a 503 with instructions."""
    try:
        storage.ensure_configured()
    except storage.StorageError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc


StorageReady = Depends(storage_ready)

#: Recordings of the patient. These need a signed photography/recording consent;
#: a PDF (a referral letter, an outside lab report) is a record, not a
#: recording, and may be attached to the patient directly.
CONSENT_REQUIRED_KINDS = frozenset({MediaKind.image, MediaKind.video, MediaKind.audio})


async def require_signed_consent(
    db, patient_id: uuid.UUID, form_instance_id: uuid.UUID
) -> FormInstance:
    """The consent gate, enforced server-side.

    The UI locks the upload button too, but that is a convenience, not a
    control: without this, any token holder could attach photos to a consent
    nobody signed.
    """
    instance = await db.get(FormInstance, form_instance_id)
    if instance is None or instance.deleted_at is not None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Form not found")
    if instance.patient_id != patient_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "That form belongs to a different patient")
    # The photo/video consent forms are what authorise media for this patient.
    if not instance.schema.unlocks_media:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "This form does not authorise media capture; attach the media to a signed "
            "photography/recording consent instead",
        )
    if not consent_signed(parse_definition(instance.schema.definition), instance.data):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "This consent has not been signed yet; save it with the signatory's name first",
        )
    return instance


@router.post("/upload-init", response_model=UploadInitResponse)
async def upload_init(
    payload: UploadInitRequest, db: DbSession, actor: ClinicalUser, request: Request
) -> UploadInitResponse:
    await get_patient_or_404(db, payload.patient_id)

    content_type = payload.content_type.split(";")[0].strip().lower()
    if content_type not in storage.ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, f"Content type {content_type!r} is not allowed"
        )
    if payload.size_bytes > settings.MAX_UPLOAD_BYTES:
        limit_gb = settings.MAX_UPLOAD_BYTES / 1024**3
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, f"File exceeds {limit_gb:.1f} GB"
        )

    kind = storage.kind_for_content_type(content_type)
    if payload.form_instance_id is not None:
        await require_signed_consent(db, payload.patient_id, payload.form_instance_id)
    elif kind in CONSENT_REQUIRED_KINDS:
        # Without a form there is no consent to check - this used to be an open
        # side door around the whole gate.
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Photos, videos and audio of the patient must be attached to a signed "
            "photography/recording consent (pass form_instance_id)",
        )

    # Checked here rather than as a route dependency so the business rules above
    # (consent gate, content type, size) still answer correctly on a box with no
    # R2 credentials.
    storage_ready()

    storage_key = storage.build_storage_key(payload.patient_id, payload.filename)

    asset = MediaAsset(
        # Assigned here, not left to the column default: the response below needs
        # the id before the row is flushed, and the column default only fires on
        # INSERT - leaving it unset made every upload-init a 500.
        id=uuid.uuid4(),
        patient_id=payload.patient_id,
        form_instance_id=payload.form_instance_id,
        field_name=payload.field_name,
        kind=kind,
        status=MediaStatus.pending,
        storage_key=storage_key,
        original_filename=payload.filename,
        content_type=content_type,
        size_bytes=payload.size_bytes,
        caption=payload.caption,
        uploaded_by_id=actor.id,
    )

    if payload.size_bytes >= settings.MULTIPART_THRESHOLD_BYTES:
        part_count = math.ceil(payload.size_bytes / MULTIPART_PART_SIZE)
        presigned = await storage.presign_multipart(storage_key, content_type, part_count)
        asset.upload_id = presigned.upload_id
        response = UploadInitResponse(
            media_asset_id=asset.id,
            storage_key=storage_key,
            multipart=True,
            expires_in=presigned.expires_in,
            upload_id=presigned.upload_id,
            part_size_bytes=MULTIPART_PART_SIZE,
            part_urls=[PartUrl(**p) for p in presigned.part_urls or []],
        )
    else:
        presigned = storage.presign_put(storage_key, content_type)
        response = UploadInitResponse(
            media_asset_id=asset.id,
            storage_key=storage_key,
            multipart=False,
            expires_in=presigned.expires_in,
            url=presigned.url,
            method=presigned.method,
            headers=presigned.headers,
        )

    db.add(asset)
    await db.flush()
    await audit.record(
        db,
        action=AuditAction.upload_init,
        entity_type="media_asset",
        entity_id=asset.id,
        patient_id=asset.patient_id,
        actor=actor,
        request=request,
        detail={
            "filename": payload.filename,
            "bytes": payload.size_bytes,
            "multipart": response.multipart,
        },
    )
    return response


@router.post("/{asset_id}/complete", response_model=MediaAssetWithUrls, dependencies=[StorageReady])
async def upload_complete(
    asset_id: uuid.UUID,
    payload: UploadCompleteRequest,
    db: DbSession,
    actor: ClinicalUser,
    request: Request,
    background: BackgroundTasks,
) -> MediaAssetWithUrls:
    asset = await _get_asset_or_404(db, asset_id)
    if asset.status is not MediaStatus.pending:
        return _with_urls(asset)

    if asset.upload_id:
        if not payload.parts:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST, "Multipart uploads must report their part ETags"
            )
        await storage.complete_multipart(
            asset.storage_key, asset.upload_id, [p.model_dump() for p in payload.parts]
        )

    head = await storage.head_object(asset.storage_key)
    if head is None:
        asset.status = MediaStatus.failed
        await db.flush()
        raise HTTPException(
            status.HTTP_409_CONFLICT, "The object is not in storage - the upload did not finish"
        )

    asset.size_bytes = payload.size_bytes or head.get("ContentLength") or asset.size_bytes
    asset.duration_seconds = payload.duration_seconds
    asset.status = MediaStatus.uploaded
    await db.flush()

    # Thumbnail generation is not on the critical path - the file is already usable.
    background.add_task(thumbnails.generate_for_asset, asset.id)

    await audit.record(
        db,
        action=AuditAction.upload_complete,
        entity_type="media_asset",
        entity_id=asset.id,
        patient_id=asset.patient_id,
        actor=actor,
        request=request,
    )
    return _with_urls(asset)


def _with_urls(asset: MediaAsset) -> MediaAssetWithUrls:
    """Thumbnail URL only. The full file is signed on demand via /view."""
    out = MediaAssetWithUrls.model_validate(asset)
    if asset.thumbnail_key:
        out.thumbnail_url = storage.presign_get(asset.thumbnail_key, content_type="image/jpeg")
    return out


async def _get_asset_or_404(db, asset_id: uuid.UUID) -> MediaAsset:
    asset = await db.get(MediaAsset, asset_id)
    if asset is None or asset.deleted_at is not None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Media not found")
    return asset


@router.get("", response_model=Page[MediaAssetWithUrls])
async def list_media(
    db: DbSession,
    _: ClinicalUser,
    patient_id: uuid.UUID | None = None,
    form_instance_id: uuid.UUID | None = None,
    kind: str | None = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> Page[MediaAssetWithUrls]:
    """Gallery listing. Signs thumbnails only - never the originals."""
    stmt = select(MediaAsset).where(
        MediaAsset.deleted_at.is_(None), MediaAsset.status != MediaStatus.pending
    )
    if patient_id:
        stmt = stmt.where(MediaAsset.patient_id == patient_id)
    if form_instance_id:
        stmt = stmt.where(MediaAsset.form_instance_id == form_instance_id)
    if kind:
        stmt = stmt.where(MediaAsset.kind == kind)

    total = await db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = await db.scalars(stmt.order_by(MediaAsset.created_at.desc()).limit(limit).offset(offset))
    return Page(items=[_with_urls(r) for r in rows], total=total, limit=limit, offset=offset)


@router.get("/{asset_id}/view", response_model=SignedUrlResponse, dependencies=[StorageReady])
async def view_url(
    asset_id: uuid.UUID, db: DbSession, actor: ClinicalUser, request: Request
) -> SignedUrlResponse:
    """Short-lived inline URL. Videos served this way support range requests, so
    `<video>` can seek without pulling the whole file."""
    asset = await _get_asset_or_404(db, asset_id)
    url = storage.presign_get(asset.storage_key, content_type=asset.content_type)
    await audit.record(
        db,
        action=AuditAction.view,
        entity_type="media_asset",
        entity_id=asset.id,
        patient_id=asset.patient_id,
        actor=actor,
        request=request,
    )
    return SignedUrlResponse(
        url=url,
        expires_in=settings.PRESIGN_VIEW_EXPIRY_SECONDS,
        content_type=asset.content_type,
        filename=asset.original_filename,
    )


@router.get("/{asset_id}/download", response_model=SignedUrlResponse, dependencies=[StorageReady])
async def download_url(
    asset_id: uuid.UUID, db: DbSession, actor: ClinicalUser, request: Request
) -> SignedUrlResponse:
    """Same mechanism as /view, but signed with Content-Disposition: attachment."""
    asset = await _get_asset_or_404(db, asset_id)
    url = storage.presign_get(
        asset.storage_key,
        download_filename=asset.original_filename,
        content_type=asset.content_type,
    )
    await audit.record(
        db,
        action=AuditAction.download,
        entity_type="media_asset",
        entity_id=asset.id,
        patient_id=asset.patient_id,
        actor=actor,
        request=request,
    )
    return SignedUrlResponse(
        url=url,
        expires_in=settings.PRESIGN_VIEW_EXPIRY_SECONDS,
        content_type=asset.content_type,
        filename=asset.original_filename,
    )


@router.patch("/{asset_id}", response_model=MediaAssetOut)
async def update_media(
    asset_id: uuid.UUID, payload: MediaUpdate, db: DbSession, actor: ClinicalUser, request: Request
) -> MediaAssetOut:
    asset = await _get_asset_or_404(db, asset_id)
    changes = payload.model_dump(exclude_unset=True)
    if "form_instance_id" in changes:
        # Re-pointing an asset is the same act as uploading it there, so it passes
        # the same gate. Detaching (null) is allowed only where the kind does not
        # need a consent at all.
        if changes["form_instance_id"] is not None:
            await require_signed_consent(db, asset.patient_id, changes["form_instance_id"])
        elif asset.kind in CONSENT_REQUIRED_KINDS:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                "Photos, videos and audio must stay attached to a signed consent",
            )
    for key, value in changes.items():
        setattr(asset, key, value)
    await db.flush()
    await audit.record(
        db,
        action=AuditAction.update,
        entity_type="media_asset",
        entity_id=asset.id,
        patient_id=asset.patient_id,
        actor=actor,
        request=request,
    )
    return MediaAssetOut.model_validate(asset)


@router.delete("/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def soft_delete_media(
    asset_id: uuid.UUID, db: DbSession, actor: DoctorUser, request: Request
) -> None:
    """Soft delete only - the object stays in R2 so it can be restored or audited."""
    asset = await _get_asset_or_404(db, asset_id)
    asset.deleted_at = datetime.now(UTC)
    await db.flush()
    await audit.record(
        db,
        action=AuditAction.soft_delete,
        entity_type="media_asset",
        entity_id=asset.id,
        patient_id=asset.patient_id,
        actor=actor,
        request=request,
    )

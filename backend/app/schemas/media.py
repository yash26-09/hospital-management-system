from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import MediaKind, MediaStatus


class UploadInitRequest(BaseModel):
    patient_id: uuid.UUID
    filename: str = Field(min_length=1, max_length=255)
    content_type: str = Field(min_length=3, max_length=128)
    size_bytes: int = Field(ge=1)
    #: Set when the upload came from a media field on a signed consent form.
    form_instance_id: uuid.UUID | None = None
    field_name: str | None = Field(default=None, max_length=128)
    caption: str | None = None


class PartUrl(BaseModel):
    part_number: int
    url: str


class UploadInitResponse(BaseModel):
    media_asset_id: uuid.UUID
    storage_key: str
    multipart: bool
    expires_in: int
    # Single-shot PUT
    url: str | None = None
    method: str = "PUT"
    headers: dict[str, str] = Field(default_factory=dict)
    # Multipart
    upload_id: str | None = None
    part_size_bytes: int | None = None
    part_urls: list[PartUrl] = Field(default_factory=list)


class CompletedPart(BaseModel):
    part_number: int
    etag: str


class UploadCompleteRequest(BaseModel):
    parts: list[CompletedPart] = Field(default_factory=list)  # multipart only
    size_bytes: int | None = None
    duration_seconds: int | None = None


class MediaAssetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    patient_id: uuid.UUID
    form_instance_id: uuid.UUID | None
    field_name: str | None
    kind: MediaKind
    status: MediaStatus
    original_filename: str
    content_type: str
    size_bytes: int | None
    width: int | None
    height: int | None
    duration_seconds: int | None
    caption: str | None
    created_at: datetime
    uploaded_by_id: uuid.UUID


class MediaAssetWithUrls(MediaAssetOut):
    """What the gallery renders: a thumbnail URL always, the full URL on demand."""

    thumbnail_url: str | None = None
    view_url: str | None = None


class SignedUrlResponse(BaseModel):
    url: str
    expires_in: int
    content_type: str
    filename: str


class MediaUpdate(BaseModel):
    caption: str | None = None
    field_name: str | None = None
    form_instance_id: uuid.UUID | None = None
    extra: dict[str, Any] | None = None

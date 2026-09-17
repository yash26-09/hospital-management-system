"""User management. Admin-only today; this is the first thing the admin panel will use."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Query, Request, status
from sqlalchemy import func, select

from app.api.deps import AdminUser, ClinicalUser, DbSession
from app.core.security import hash_password
from app.models import AuditAction, User
from app.schemas.auth import ClinicianOut, UserCreate, UserOut, UserUpdate
from app.schemas.common import Page
from app.services import audit

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=Page[UserOut])
async def list_users(
    db: DbSession,
    _: AdminUser,
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    include_deleted: bool = False,
) -> Page[UserOut]:
    stmt = select(User)
    if not include_deleted:
        stmt = stmt.where(User.deleted_at.is_(None))

    total = await db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = await db.scalars(stmt.order_by(User.created_at.desc()).limit(limit).offset(offset))
    return Page(
        items=[UserOut.model_validate(r) for r in rows], total=total, limit=limit, offset=offset
    )


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: UserCreate, db: DbSession, actor: AdminUser, request: Request
) -> UserOut:
    email = payload.email.lower()
    if await db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "A user with that email already exists")

    user = User(
        email=email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role=payload.role,
    )
    db.add(user)
    await db.flush()
    await audit.record(
        db,
        action=AuditAction.create,
        entity_type="user",
        entity_id=user.id,
        actor=actor,
        request=request,
        detail={"email": email, "role": payload.role.value},
    )
    return UserOut.model_validate(user)


@router.patch("/{user_id}", response_model=UserOut)
async def update_user(
    user_id: uuid.UUID, payload: UserUpdate, db: DbSession, actor: AdminUser, request: Request
) -> UserOut:
    user = await db.get(User, user_id)
    if user is None or user.deleted_at is not None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")

    changes = payload.model_dump(exclude_unset=True)
    if "password" in changes:
        user.hashed_password = hash_password(changes.pop("password"))
    for key, value in changes.items():
        setattr(user, key, value)

    await db.flush()
    await audit.record(
        db,
        action=AuditAction.update,
        entity_type="user",
        entity_id=user.id,
        actor=actor,
        request=request,
        detail={"fields": sorted(changes)},
    )
    return UserOut.model_validate(user)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def deactivate_user(
    user_id: uuid.UUID, db: DbSession, actor: AdminUser, request: Request
) -> None:
    user = await db.get(User, user_id)
    if user is None or user.deleted_at is not None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    if user.id == actor.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot deactivate your own account")

    user.deleted_at = datetime.now(UTC)
    user.is_active = False
    await db.flush()
    await audit.record(
        db,
        action=AuditAction.soft_delete,
        entity_type="user",
        entity_id=user.id,
        actor=actor,
        request=request,
    )


@router.get("/clinicians", response_model=list[ClinicianOut])
async def list_clinicians(db: DbSession, _: ClinicalUser) -> list[ClinicianOut]:
    """Names for the ledger's Doctor filter.

    Every active account, because an admin who fills a casepaper still has to be
    filterable as its author. Deliberately narrower than `GET /users`, which is
    admin-only: this exposes a name and a role, never an email or account state.
    """
    rows = await db.scalars(
        select(User)
        .where(
            User.deleted_at.is_(None),
            User.is_active.is_(True),
        )
        .order_by(User.full_name, User.email)
    )
    return [
        ClinicianOut(id=user.id, full_name=user.full_name or user.email, role=user.role)
        for user in rows
    ]

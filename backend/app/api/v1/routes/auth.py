from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Request, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from app.models import AuditAction, User
from app.schemas.auth import LoginRequest, LoginResponse, RefreshRequest, TokenPair, UserOut
from app.services import audit

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
async def login(payload: LoginRequest, db: DbSession, request: Request) -> LoginResponse:
    user = await db.scalar(
        select(User).where(User.email == payload.email.lower(), User.deleted_at.is_(None))
    )

    if user is None or not verify_password(payload.password, user.hashed_password):
        await audit.record(
            db,
            action=AuditAction.login_failed,
            entity_type="user",
            request=request,
            detail={"email": payload.email.lower()},
        )
        # The 401 below makes get_db roll back, which would erase the entry.
        await db.commit()
        # Same message either way - do not leak which emails exist.
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")

    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account has been deactivated")

    await audit.record(
        db,
        action=AuditAction.login,
        entity_type="user",
        entity_id=user.id,
        actor=user,
        request=request,
    )

    return LoginResponse(
        access_token=create_access_token(user.id, user.role.value, user.full_name),
        refresh_token=create_refresh_token(user.id),
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserOut.model_validate(user),
    )


@router.post("/refresh", response_model=TokenPair)
async def refresh(payload: RefreshRequest, db: DbSession) -> TokenPair:
    claims = decode_token(payload.refresh_token, expected_type="refresh")
    if claims is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired refresh token")

    user = await db.scalar(
        select(User).where(User.id == uuid.UUID(claims["sub"]), User.deleted_at.is_(None))
    )
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User is inactive or no longer exists")

    return TokenPair(
        access_token=create_access_token(user.id, user.role.value, user.full_name),
        refresh_token=create_refresh_token(user.id),
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)

"""Shared route dependencies: DB session, current user, RBAC guards."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.db.session import get_db
from app.models import User, UserRole

bearer_scheme = HTTPBearer(auto_error=False)

DbSession = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: DbSession,
) -> User:
    if credentials is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")

    payload = decode_token(credentials.credentials, expected_type="access")
    if payload is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")

    try:
        user_id = uuid.UUID(payload["sub"])
    except (KeyError, ValueError) as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Malformed token") from exc

    # One indexed PK lookup per request; the JWT itself stays the source of truth
    # for identity, this only enforces deactivation.
    user = await db.scalar(select(User).where(User.id == user_id, User.deleted_at.is_(None)))
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User is inactive or no longer exists")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


class RequireRoles:
    """RBAC guard. `admin` implicitly satisfies every requirement."""

    def __init__(self, *roles: UserRole) -> None:
        self.roles: Sequence[UserRole] = roles

    def __call__(self, user: CurrentUser) -> User:
        if user.role is UserRole.admin or user.role in self.roles:
            return user
        allowed = ", ".join(r.value for r in self.roles)
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            f"Requires one of the following roles: {allowed}",
        )


require_clinical = RequireRoles(UserRole.doctor, UserRole.staff)
require_doctor = RequireRoles(UserRole.doctor)
require_admin = RequireRoles(UserRole.admin)

ClinicalUser = Annotated[User, Depends(require_clinical)]
DoctorUser = Annotated[User, Depends(require_doctor)]
AdminUser = Annotated[User, Depends(require_admin)]

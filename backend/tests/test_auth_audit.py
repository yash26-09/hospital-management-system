"""A failed login must leave a trace even though the request itself fails."""

import pytest
from fastapi import HTTPException

from app.api.v1.routes.auth import login
from app.models import AuditAction
from app.schemas.auth import LoginRequest


class FakeSession:
    """Just enough of AsyncSession: what was added, and whether it was committed."""

    def __init__(self) -> None:
        self.pending: list = []
        self.committed: list = []

    async def scalar(self, _):
        return None  # no such user

    def add(self, row) -> None:
        self.pending.append(row)

    async def flush(self) -> None:
        pass

    async def commit(self) -> None:
        self.committed += self.pending
        self.pending = []


async def test_failed_login_is_committed_before_the_401():
    db = FakeSession()
    payload = LoginRequest(email="nobody@example.com", password="wrong-password")
    with pytest.raises(HTTPException) as caught:
        await login(payload, db, None)
    assert caught.value.status_code == 401
    assert [row.action for row in db.committed] == [AuditAction.login_failed]

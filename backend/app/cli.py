"""Small operational CLI.

python -m app.cli seed                      # bootstrap admin + form schemas
python -m app.cli seed --update             # also refresh existing definitions (dev only)
python -m app.cli create-user a@b.c pw doctor "Dr Name"
python -m app.cli import-schema path/to/definition.json
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from sqlalchemy import select

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import FormSchema, User, UserRole
from app.seeds.form_schemas import ALL_SEED_SCHEMAS
from app.services.form_engine import parse_definition


async def _upsert_schema(db, raw: dict, *, update: bool = False) -> str:
    definition = parse_definition(raw)
    existing = await db.scalar(
        select(FormSchema).where(
            FormSchema.key == definition.key, FormSchema.version == definition.version
        )
    )
    if existing:
        if not update:
            return f"  = {definition.key} v{definition.version} already present"

        # Development convenience only. In production, editing a schema that has
        # filled instances publishes v+1 (see PATCH /form-schemas) so a signed
        # form still renders exactly as it was signed. This overwrites in place,
        # which is safe while iterating on a form nobody has relied on yet.
        existing.definition = raw
        existing.title = definition.title
        existing.title_mr = definition.title_mr
        existing.category = definition.category
        existing.description = definition.description
        existing.unlocks_media = definition.unlocks_media
        return f"  ~ {definition.key} v{definition.version} definition refreshed"

    db.add(
        FormSchema(
            key=definition.key,
            version=definition.version,
            title=definition.title,
            title_mr=definition.title_mr,
            category=definition.category,
            description=definition.description,
            unlocks_media=definition.unlocks_media,
            definition=raw,
            is_active=True,
        )
    )
    return f"  + {definition.key} v{definition.version}"


async def seed(flag: str = "") -> None:
    update = flag in {"--update", "-u"}
    async with SessionLocal() as db:
        admin = await db.scalar(select(User).where(User.email == settings.FIRST_ADMIN_EMAIL))
        if admin is None:
            db.add(
                User(
                    email=settings.FIRST_ADMIN_EMAIL,
                    hashed_password=hash_password(settings.FIRST_ADMIN_PASSWORD),
                    full_name="Administrator",
                    role=UserRole.admin,
                )
            )
            print(f"  + admin user {settings.FIRST_ADMIN_EMAIL}")
        else:
            print(f"  = admin user {settings.FIRST_ADMIN_EMAIL} already present")

        for raw in ALL_SEED_SCHEMAS:
            print(await _upsert_schema(db, raw, update=update))

        await db.commit()
    print("seed complete")


async def create_user(email: str, password: str, role: str, full_name: str = "") -> None:
    async with SessionLocal() as db:
        if await db.scalar(select(User.id).where(User.email == email.lower())):
            print(f"user {email} already exists")
            return
        db.add(
            User(
                email=email.lower(),
                hashed_password=hash_password(password),
                full_name=full_name,
                role=UserRole(role),
            )
        )
        await db.commit()
    print(f"created {role} {email}")


async def import_schema(path: str) -> None:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    async with SessionLocal() as db:
        print(await _upsert_schema(db, raw))
        await db.commit()


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        raise SystemExit(1)

    command, *args = sys.argv[1:]
    match command:
        case "seed":
            asyncio.run(seed(*args))
        case "create-user":
            asyncio.run(create_user(*args))
        case "import-schema":
            asyncio.run(import_schema(*args))
        case _:
            print(f"unknown command {command!r}")
            print(__doc__)
            raise SystemExit(1)


if __name__ == "__main__":
    main()

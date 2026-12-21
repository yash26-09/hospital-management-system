"""Small operational CLI.

python -m app.cli seed                      # bootstrap admin + form schemas
python -m app.cli seed --update             # also refresh existing definitions (dev only)
python -m app.cli create-user a@b.c pw doctor "Dr Name"
python -m app.cli import-schema path/to/definition.json
python -m app.cli r2-cors https://seva.example.in [more origins]   # allow browser uploads
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from sqlalchemy import func, select

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import FormSchema, Medicine, User, UserRole
from app.seeds.form_schemas import ALL_SEED_SCHEMAS
from app.seeds.medicines import SAMPLE_MEDICINES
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


async def _seed_sample_medicines(db) -> str:
    """Fill an empty medicine list with samples, once.

    Counts soft-deleted rows too: once the clinic has touched its list, even by
    removing every sample, nothing is ever put back.
    """
    if await db.scalar(select(func.count()).select_from(Medicine)):
        return "  = medicine list already started"
    for name, generic_name, dosage_form, strength in SAMPLE_MEDICINES:
        db.add(
            Medicine(
                name=name, generic_name=generic_name, dosage_form=dosage_form, strength=strength
            )
        )
    return f"  + {len(SAMPLE_MEDICINES)} sample medicines"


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

        print(await _seed_sample_medicines(db))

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


def r2_cors(*origins: str) -> None:
    """Let the web app's origin(s) upload straight to the R2 bucket.

    Without this the browser blocks every presigned PUT with a CORS error, and
    multipart video uploads also need the ETag response header exposed.
    """
    from app.services import storage

    if not origins:
        print("usage: python -m app.cli r2-cors https://your-domain [http://localhost:3010]")
        raise SystemExit(1)
    bad = [o for o in origins if not o.startswith(("https://", "http://")) or o.endswith("/")]
    if bad:
        print(f"origins must look like https://host (no trailing slash): {bad}")
        raise SystemExit(1)
    storage.apply_bucket_cors(list(origins))
    print(f"CORS set on bucket {settings.R2_BUCKET!r} for: {', '.join(origins)}")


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
        case "r2-cors":
            r2_cors(*args)
        case _:
            print(f"unknown command {command!r}")
            print(__doc__)
            raise SystemExit(1)


if __name__ == "__main__":
    main()

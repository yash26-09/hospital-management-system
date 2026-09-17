#!/usr/bin/env bash
# Dev entrypoint: wait for Postgres, migrate, seed, then run with reload.
set -euo pipefail

echo "waiting for postgres..."
until python -c "
import asyncio, asyncpg, os, urllib.parse as u
url = u.urlparse(os.environ['DATABASE_URL'].replace('+asyncpg', ''))
async def main():
    conn = await asyncpg.connect(user=url.username, password=url.password,
                                 host=url.hostname, port=url.port or 5432,
                                 database=url.path.lstrip('/'))
    await conn.close()
asyncio.run(main())
" 2>/dev/null; do
  sleep 1
done

echo "running migrations..."
alembic upgrade head

echo "seeding admin user and example form schemas..."
python -m app.cli seed

exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

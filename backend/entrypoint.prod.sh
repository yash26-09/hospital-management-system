#!/bin/sh
# Production entrypoint: migrate, seed (idempotent), then serve.
#
# No --reload and no source mount - the image is the release. Compose waits for
# Postgres to be healthy before starting this container.
set -eu

echo "running migrations..."
alembic upgrade head

# Creates the first admin only if missing and inserts any seed form schemas that
# are not there yet. Never overwrites an existing definition.
echo "seeding..."
python -m app.cli seed

# Only Caddy can reach this port (it is not published), so trusting forwarded
# headers from any peer is safe and gives the audit log the real client IP.
echo "starting API with ${WEB_CONCURRENCY:-2} workers..."
exec uvicorn app.main:app \
  --host 0.0.0.0 --port 8000 \
  --workers "${WEB_CONCURRENCY:-2}" \
  --proxy-headers --forwarded-allow-ips="*" \
  --no-server-header

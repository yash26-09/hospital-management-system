#!/bin/sh
# Nightly Postgres backup, run by the `backup` service in docker-compose.prod.yml.
#
# Writes compressed custom-format dumps to /backups (./backups on the host) and
# prunes ones older than BACKUP_KEEP_DAYS. Restore with:
#   docker compose -f docker-compose.prod.yml exec -T db \
#     pg_restore -U seva -d seva --clean --if-exists < backups/seva-YYYYMMDD-HHMMSS.dump
#
# These files live on the same server as the database, so they protect against
# mistakes and corruption, NOT against losing the server. Copy them off-site.
set -eu

KEEP_DAYS="${BACKUP_KEEP_DAYS:-14}"
INTERVAL_SECONDS="${BACKUP_INTERVAL_SECONDS:-86400}"
mkdir -p /backups

while true; do
  stamp="$(date -u +%Y%m%d-%H%M%S)"
  target="/backups/seva-${stamp}.dump"
  # Write to a temp name first so a half-written dump never looks like a backup.
  if pg_dump -h db -U seva -d seva --format=custom --file="${target}.partial"; then
    mv "${target}.partial" "${target}"
    echo "$(date -u +%FT%TZ) backup ok: ${target} ($(du -h "${target}" | cut -f1))"
  else
    rm -f "${target}.partial"
    echo "$(date -u +%FT%TZ) BACKUP FAILED" >&2
  fi
  find /backups -name 'seva-*.dump' -mtime +"${KEEP_DAYS}" -delete
  sleep "${INTERVAL_SECONDS}"
done

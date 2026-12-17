#!/usr/bin/env bash
set -euo pipefail

# Create a PostgreSQL custom-format backup from the Compose database service.
# Override BACKUP_FILE to choose a destination; the file is created with mode 0600.
BACKUP_FILE="${BACKUP_FILE:-backups/linkqaz-$(date -u +%Y%m%dT%H%M%SZ).dump}"
BACKUP_DIR="$(dirname "$BACKUP_FILE")"
mkdir -p "$BACKUP_DIR"
umask 077

if ! docker compose ps --status running --services | grep -qx 'db'; then
  echo "The Compose 'db' service must be running. Start it with: docker compose up -d db" >&2
  exit 1
fi

tmp_file="$(mktemp "${BACKUP_FILE}.tmp.XXXXXX")"
cleanup() { rm -f "$tmp_file"; }
trap cleanup EXIT

docker compose exec -T db sh -lc 'pg_dump --format=custom --no-owner --no-privileges -U "$POSTGRES_USER" -d "$POSTGRES_DB"' > "$tmp_file"
test -s "$tmp_file"
docker compose exec -T db pg_restore --list < "$tmp_file" >/dev/null
mv "$tmp_file" "$BACKUP_FILE"
chmod 600 "$BACKUP_FILE"
trap - EXIT

echo "Backup created and archive-validated: $BACKUP_FILE"
echo "Store a copy outside this host before relying on it for disaster recovery."

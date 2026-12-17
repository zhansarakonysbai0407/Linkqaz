#!/usr/bin/env bash
set -euo pipefail

# Restore a custom-format backup into an EXISTING database.
# Destructive: objects present in the target database may be dropped/recreated.
BACKUP_FILE="${BACKUP_FILE:-}"
RESTORE_DATABASE="${RESTORE_DATABASE:-}"
RESTORE_CONFIRM="${RESTORE_CONFIRM:-}"

if [[ -z "$BACKUP_FILE" || ! -f "$BACKUP_FILE" ]]; then
  echo "Set BACKUP_FILE to an existing custom-format .dump file." >&2
  exit 1
fi
if [[ -z "$RESTORE_DATABASE" ]]; then
  echo "Set RESTORE_DATABASE explicitly to the target database name." >&2
  exit 1
fi
if [[ "$RESTORE_CONFIRM" != "YES" ]]; then
  echo "Restore is destructive. Set RESTORE_CONFIRM=YES after verifying the target." >&2
  exit 1
fi
if ! docker compose ps --status running --services | grep -qx 'db'; then
  echo "The Compose 'db' service must be running." >&2
  exit 1
fi

docker compose exec -T db pg_restore --list < "$BACKUP_FILE" >/dev/null
echo "Restoring $BACKUP_FILE into database '$RESTORE_DATABASE'..."
docker compose exec -T db pg_restore \
  --exit-on-error --clean --if-exists --no-owner --no-privileges \
  --username linkqaz --dbname "$RESTORE_DATABASE" - < "$BACKUP_FILE"
echo "Restore completed. Verify application data and run smoke tests before routing traffic."

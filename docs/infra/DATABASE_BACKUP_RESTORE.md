# PostgreSQL backup and restore runbook

This runbook covers the PostgreSQL service in the local/staging Docker Compose stack. It is a repeatable procedure, not proof that an off-site production backup or managed-database backup policy exists.

## Prerequisites

- Docker Engine and the Compose plugin are installed.
- Run commands from the repository root.
- The Compose `db` service is running: `docker compose up -d db`.
- The operator has access to the host directory used for backup files.
- Never commit backup files; they contain user data.

## Create a backup

```bash
docker compose up -d db
BACKUP_FILE="backups/linkqaz-$(date -u +%Y%m%dT%H%M%SZ).dump" bash infra/backup/backup.sh
```

The script uses PostgreSQL custom archive format, validates the archive with `pg_restore --list`, creates the file with restrictive permissions (0600), and only publishes the final filename after validation.

Keep at least one encrypted copy in a separate account or storage location with restricted access. The repository script does not upload backups to cloud storage or encrypt them at rest; configure those controls in the target hosting environment. Do not store production backups in GitHub or commit them to this repository.

## Restore into a target database

**Warning: restore uses `--clean --if-exists` and replaces objects in the selected target database. Verify the target name and obtain the required approval first.**

```bash
RESTORE_DATABASE=linkqaz_restore_test \
BACKUP_FILE=backups/linkqaz-example.dump \
RESTORE_CONFIRM=YES \
bash infra/backup/restore.sh
```

The target database must already exist. For a production recovery, stop application writes, create a fresh pre-restore backup, restore to the intended database, validate schema and representative records, run API smoke tests, then resume traffic. Keep the pre-restore backup until recovery is accepted.

## CI restore drill

The Docker Compose CI job creates a backup, creates an isolated temporary database, restores the archive into that database, and verifies that the Alembic version table exists. The temporary database is dropped during cleanup. This verifies the scripts and archive round trip against the Compose PostgreSQL image; it is not a timed disaster-recovery exercise against production.

## Operational checklist

- [ ] Schedule backups according to the production data-loss tolerance (RPO).
- [ ] Define a recovery-time objective (RTO) and test it in the actual hosting environment.
- [ ] Encrypt backups at rest and in transit; restrict access and audit downloads.
- [ ] Keep copies outside the database host/account and define retention.
- [ ] Alert on failed or stale backups.
- [ ] Perform and record periodic restore drills.
- [ ] Never commit `.dump`, `.sql`, or credential files.

## Limitations

No production cloud account, managed PostgreSQL instance, object-storage bucket, encryption key, retention policy, or backup alert destination is configured by these scripts. Those must be provisioned and verified before claiming production disaster-recovery coverage.

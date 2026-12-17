# Infrastructure Information — LinkQaz

## Verified environment
The repository currently provides Docker Compose for local development and CI. The Compose stack includes:
- PostgreSQL 16 with a persistent named volume and database health check.
- FastAPI backend with Alembic migrations and /ready health check.
- React production build served by Nginx.
- Frontend startup waits for backend health.

## Security and operational controls in repository
- JWT secret validation in production mode.
- Configurable CORS origins.
- Nginx Content Security Policy and browser security headers.
- Gitleaks full-history secret scanning in CI.
- Python and npm dependency vulnerability audits.
- Separate process liveness (/health) and database readiness (/ready) endpoints.
- PostgreSQL custom-format backup and guarded restore scripts.
- CI backup/restore round-trip test into an isolated database.

## Backup procedure
Create a backup:

```bash
docker compose up -d db
BACKUP_FILE="backups/linkqaz-$(date -u +%Y%m%dT%H%M%SZ).dump" bash infra/backup/backup.sh
```

Restore to an existing isolated target database (destructive to objects in that target):

```bash
RESTORE_DATABASE=linkqaz_restore_test \
BACKUP_FILE=backups/linkqaz-example.dump \
RESTORE_CONFIRM=YES \
bash infra/backup/restore.sh
```

See docs/infra/DATABASE_BACKUP_RESTORE.md for operator warnings and recovery checks.

## Not yet provisioned or verified
- Registered public .kz domain and DNS records.
- HTTPS/TLS certificate and SSL Labs report.
- Public staging or production deployment URL.
- Kubernetes cluster, Helm/Kustomize manifests, HPA, PDB, and resource limits.
- Managed PostgreSQL, pooler, Redis/queue, and cloud secret manager.
- Full OpenTelemetry traces, metrics, logs, RED/USE dashboards, and phone alerts.
- Terraform/OpenTofu infrastructure state.
- Off-site encrypted backups, retention policy, backup alerting, and production restore drill.
- Progressive load tests from 1K to 100K users.

A successful GitHub Actions run verifies only the CI environment. It is not evidence that the above production infrastructure exists.

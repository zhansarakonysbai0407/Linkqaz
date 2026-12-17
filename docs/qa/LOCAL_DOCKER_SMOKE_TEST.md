# Local Docker Compose Smoke Test

This checklist verifies the LinkQaz stack on a developer workstation. It is intentionally separate from CI: a passing CI run does not prove that a teammate's local Docker installation or browser session works.

## Prerequisites

- Docker Desktop (Mac/Windows) or Docker Engine with the Compose v2 plugin (Linux).
- Git and a clone of this repository.
- Ports `3000`, `8000`, and the configured PostgreSQL port available.

## Start the application

From the repository root:

```bash
docker compose config
docker compose up --build -d
docker compose ps
```

Wait until the backend and database report healthy. If a service keeps restarting, inspect its logs:

```bash
docker compose logs --tail=150 backend
docker compose logs --tail=150 frontend
docker compose logs --tail=150 db
```

## Verify the running services

Open these URLs in a browser:

- Frontend: http://localhost:3000
- Backend readiness: http://localhost:8000/ready
- Interactive API documentation: http://localhost:8000/docs

Expected result: the frontend responds, readiness reports a healthy API/database state, and Swagger UI loads. Use the actual route responses and UI flows implemented in the current branch; do not assume that every documented future feature is already available.

## Minimum manual checks

- [ ] Frontend loads without a blank screen.
- [ ] Browser developer console has no uncaught application errors on initial load.
- [ ] Readiness endpoint responds successfully.
- [ ] Swagger UI loads and lists the current API operations.
- [ ] A supported API read operation returns the expected response.
- [ ] A supported create/update flow can be completed with valid test data, if that flow is enabled in the current build.
- [ ] Refreshing the frontend does not break the current route.
- [ ] Narrow viewport (mobile width) remains usable.
- [ ] No credentials, access tokens, or personal data appear in browser console output or container logs.

Record the date, branch/commit, Docker version, browser, checked flows, and any failures. Redact secrets and personal data from screenshots and logs before sharing them.

## Stop the stack

```bash
docker compose down
```

To also delete the local database volume (destructive; removes local test data):

```bash
docker compose down -v
```

Do not run the second command if you need to preserve local data.

## Troubleshooting

- **Docker daemon unavailable:** open Docker Desktop and wait for it to finish starting, then retry `docker compose ps`.
- **Port already allocated:** identify the process using the port or adjust the local Compose port mapping; do not expose database ports publicly.
- **Environment variable missing:** compare the local environment with the repository's example env file. Never commit a real `.env` file.
- **Database not ready:** inspect database and backend logs, then retry readiness after the database health check succeeds.
- **Stale containers:** run `docker compose down` followed by `docker compose up --build -d`; avoid `down -v` unless deleting local data is intended.

## Evidence boundary

A completed checklist is a local developer smoke test only. It is not evidence of a public staging/production deployment, external user acceptance, or production security review.

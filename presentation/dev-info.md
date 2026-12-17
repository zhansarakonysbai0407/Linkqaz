# Development Information — LinkQaz

## Stack
- Frontend: React 18, Vite, Nginx.
- Backend: Python 3.11+, FastAPI, SQLAlchemy, Alembic.
- Database: PostgreSQL in Docker Compose; SQLite supported for local development.
- Authentication: JWT bearer tokens and Argon2 password hashing.
- External integrations: OpenAI-compatible API for bio drafts; Telegram Bot API for lead notifications; SMTP provider for verification and password-reset emails.
- Runtime: Docker Compose.
- CI: GitHub Actions.

## Architecture and data flow
1. Browser loads the React app from Nginx.
2. React calls the FastAPI REST API.
3. FastAPI validates input, verifies the authenticated creator and ownership boundary, then reads/writes PostgreSQL.
4. Public outbound link clicks pass through a tracked redirect route.
5. Collaboration submissions are stored as leads and appear only in the owner's inbox.
6. Optional AI, Telegram, and SMTP integrations are called by the backend; credentials remain server-side.

## External integration details
See [External API Integration Inventory](../docs/specs/EXTERNAL_API_INTEGRATIONS.md).
- AI provider: HTTPX timeout 30 seconds.
- Telegram Bot API: HTTPX timeout 8 seconds; notification failure does not discard a stored lead.
- SMTP provider: SMTP socket timeout 10 seconds; STARTTLS or implicit TLS is configurable.
- **Known gap:** automatic exponential retries with jitter and circuit breakers are not implemented. SMTP is not a third HTTP API, so the strict three-API rubric is not yet satisfied.

## Implemented engineering controls
- Alembic database migrations.
- Backend tests for authentication, CRUD, public page, click tracking, lead capture, and ownership boundaries.
- Playwright browser tests for registration/login, publishing, click attribution, lead submission, and inbox status updates.
- Mobile layout checks at 360px and 390px.
- Frontend component tests: 9 passed on the recorded full CI run.
- Backend tests: 97 passed on the recorded full CI run.
- Production frontend build passed.
- Python dependency audit, npm dependency audit, workflow YAML validation, and Gitleaks history scanning.
- Content Security Policy and security headers.
- PostgreSQL backup/restore scripts with an isolated CI restore drill.

Latest full CI: [run 50120841161](https://github.com/zhansarakonysbai0407/Linkqaz/actions/runs/50120841161), head commit `52bbbcbb8d2a7cfb1f7aba5883cfa70056a35efd`. All six jobs completed successfully: backend tests, frontend tests/build, Docker Compose runtime, migrations, backup/restore, responsive browser checks, dependency audits, workflow YAML validation, and secret scanning.

## Local development
From repository root:

```bash
docker compose up --build
```

- Frontend: http://localhost:3000
- API: http://localhost:8000
- Swagger: http://localhost:8000/docs
- Liveness: http://localhost:8000/health
- Readiness: http://localhost:8000/ready

## Current limitations
- No persisted multi-agent graph orchestrator or autonomous mobile-to-deployment pipeline is implemented.
- AI scope is currently bio drafting, not autonomous code changes.
- No committed OpenAPI 3.1 contract/drift gate or frontend-generated typed client is evidenced.
- No custom skill inventory with usage evidence is present.
- Strict three non-trivial external HTTP API requirement remains open: two HTTP APIs and one SMTP integration are present.
- Automatic exponential retries, jitter, and circuit breakers are not implemented for provider calls.
- Production .kz hosting, Kubernetes, full OpenTelemetry, phone alerting, and 1K–100K load-test evidence are not provisioned.

# Development Information — LinkQaz

## Stack
- Frontend: React 18, Vite, Nginx.
- Backend: Python 3.11+, FastAPI, SQLAlchemy, Alembic.
- Database: PostgreSQL in Docker Compose; SQLite supported for local development.
- Authentication: JWT bearer tokens and Argon2 password hashing.
- Optional integrations: OpenAI-compatible API for bio drafts; Telegram Bot API for lead notifications.
- Runtime: Docker Compose.
- CI: GitHub Actions.

## Architecture and data flow
1. Browser loads the React app from Nginx.
2. React calls the FastAPI REST API.
3. FastAPI validates input, verifies the authenticated creator and ownership boundary, then reads/writes PostgreSQL.
4. Public outbound link clicks pass through a tracked redirect route.
5. Collaboration submissions are stored as leads and appear only in the owner's inbox.
6. Optional AI and Telegram integrations are called by the backend; their credentials remain server-side.

## Implemented engineering controls
- Alembic database migrations.
- Backend tests for authentication, CRUD, public page, click tracking, lead capture, and ownership boundaries.
- Playwright browser tests for registration/login, publishing, click attribution, lead submission, and inbox status updates.
- Mobile layout checks at 360px and 390px.
- Frontend component tests are being introduced; confirm the latest CI run before reporting them as passing.
- Python dependency audit, npm dependency audit, and Gitleaks history scanning.
- Content Security Policy and security headers.
- PostgreSQL backup/restore scripts with an isolated CI restore drill.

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
- No OpenAPI drift generation gate, custom skill inventory, or full prompt evaluation pipeline is evidenced.
- Email verification, password reset, account deletion/export, and advanced analytics remain open.
- Do not claim three nontrivial external APIs; only optional AI and Telegram provider integrations are currently present.

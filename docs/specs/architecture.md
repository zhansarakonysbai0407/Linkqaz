# LinkQaz system architecture

## Status and source of truth

This document describes the implementation in the `feature/public-creator-page` branch. It is an engineering map, not a claim that LinkQaz is publicly deployed. The local Compose stack and CI runtime are implemented; a public production host, domain, TLS termination, and production credentials still require external setup.

## 1. System overview

LinkQaz is a responsive creator mini-site and collaboration lead-capture application.

```text
Browser
  |
  v
React + Vite application (Nginx in Docker)
  |
  | HTTP / JSON + bearer access token
  v
FastAPI application
  |                |
  | SQLAlchemy     | shared rate-limit counters
  v                v
PostgreSQL        Redis
  |
  +-- creators
  +-- creator_links
  +-- link_clicks
  +-- creator_leads
  +-- AI audit events and email action tokens
```

The frontend is a single-page React application. The backend owns authentication, authorization, validation, persistence, redirects, analytics, lead handling, and optional provider integrations. PostgreSQL stores durable application data. Redis supports shared rate limiting in deployed environments.

## 2. Technology stack

| Layer | Technology | Responsibility |
| --- | --- | --- |
| Web client | React, Vite | Public creator pages and private dashboard |
| Static web server | Nginx | Serves the production frontend build |
| API | Python 3.11+, FastAPI, Pydantic | HTTP routes, validation, OpenAPI |
| ORM | SQLAlchemy | Database models and queries |
| Migrations | Alembic | Versioned schema changes |
| Database | PostgreSQL 16; SQLite for local development | Persistent creator and activity data |
| Rate limiting | Redis in production; in-memory development fallback | Per-client request limits |
| Authentication | JWT bearer tokens, Argon2 password hashing | Authenticated creator sessions |
| Tests | pytest, Vitest, Playwright | API, component, and browser regression coverage |
| Delivery | Docker Compose, GitHub Actions | Reproducible local stack and CI validation |

## 3. Frontend responsibilities

The React client provides:
- registration, sign-in, and sign-out;
- authenticated creator dashboard;
- creator profile editing and publishing;
- link creation, editing, deletion, ordering, and category/schedule controls;
- public creator route at `/u/{username}`;
- click analytics and CSV export;
- collaboration lead inbox, status updates, notes, and filters;
- optional AI bio drafting and Telegram destination settings.

The frontend calls the API using JSON requests. Protected requests include an access token in the `Authorization: Bearer` header. API base URL is configured through `VITE_API_URL`.

## 4. Backend responsibilities and key routes

| Area | Method and route | Access |
| --- | --- | --- |
| Registration | `POST /api/v1/auth/register` | Public |
| Login | `POST /api/v1/auth/login` | Public |
| Current account | `GET /api/v1/auth/me` | Authenticated |
| Creator profile | `PATCH /api/v1/creators/{username}` | Owner only |
| Public creator page | `GET /api/v1/creators/{username}` | Published pages only |
| Publish page | `PATCH /api/v1/creators/{username}/publish` | Owner only |
| Creator links | `POST/PATCH/DELETE` link routes | Owner only |
| Reorder links | `PATCH /api/v1/creators/{username}/links/reorder` | Owner only |
| Tracked redirect | `GET /r/{link_id}` | Public |
| Analytics | `GET /api/v1/analytics` | Owner only |
| Analytics export | `GET /api/v1/analytics/export` | Owner only |
| Collaboration request | `POST /api/v1/creators/{username}/leads` | Public, validated |
| Lead inbox | `GET /api/v1/leads` | Owner only |
| Lead update | `PATCH /api/v1/leads/{lead_id}` | Owner only |
| AI bio draft | `POST /api/v1/ai/generate-bio` | Authenticated |
| Readiness | `GET /ready` | Operational |
| Liveness | `GET /health` | Operational |

The API exposes its generated OpenAPI document and Swagger UI at `/docs` when the API is running.

## 5. Data model

- **Creator**: unique username, optional email, password hash, display name, bio, theme, social preview fields, publication state, and optional Telegram destination.
- **CreatorLink**: creator ownership, title, URL, category, display position, active state, and optional publication/expiry timestamps.
- **LinkClick**: link reference and click timestamp. The analytics API scopes results to the authenticated creator.
- **CreatorLead**: creator ownership, sender name/email/message, status, internal notes, and creation timestamp.
- **AIAuditEvent**: creator, action name, prompt version, status, confirmation boundary, and timestamp.
- **EmailActionToken**: hashed one-time action token, purpose, expiry, and creator ownership.

Creator-owned resources use foreign keys and backend ownership checks. Public creator responses must omit private account fields such as email and password hashes.

## 6. Request and data flows

### Publish and visit a creator page
1. Creator registers or signs in.
2. Creator edits profile details and adds links in the dashboard.
3. Creator publishes the page.
4. A visitor opens `/u/{username}`.
5. The frontend requests the public creator API response.
6. The API returns only published public profile data and active/eligible links.

### Tracked outbound link
1. Visitor selects a link on a public page.
2. Browser requests `GET /r/{link_id}`.
3. API records a click event and redirects to the configured destination.
4. The creator's authenticated analytics view aggregates only that creator's link activity.

### Collaboration request
1. Visitor submits the public contact form.
2. API validates the request and applies rate limiting/spam controls.
3. API persists a lead associated with the page owner.
4. Optional Telegram notification is attempted; notification failure must not discard the saved lead.
5. The creator reviews the lead in the private inbox.

### AI bio draft
1. Authenticated creator submits a brief, language, and tone.
2. Backend checks tool authorization and provider configuration.
3. Backend requests a draft from the configured OpenAI-compatible provider.
4. Draft is returned for human review; it is not automatically published.
5. An audit event records the action and prompt version.

## 7. Security and privacy boundaries

- Passwords are stored as Argon2 hashes; clients never receive password hashes.
- Protected operations require a valid bearer token and enforce creator ownership server-side.
- Public profile endpoints expose published public data only.
- JWT signing secret must be supplied as a sufficiently long non-placeholder value in production.
- Production rate limiting requires Redis; the API fails closed for rate-limited routes if Redis is unavailable.
- Provider credentials (AI, Telegram, SMTP) belong in backend environment variables, never in frontend bundles or committed files.
- CORS origins should be restricted to the deployed frontend origins.
- API rate limits cover registration, login, public lead submissions, tracked redirects, and email actions.
- Database and Redis should remain private in a production network. Use HTTPS at the public reverse proxy.

## 8. Local runtime

From the repository root:

```bash
docker compose up --build
```

Expected local endpoints:
- Frontend: `http://localhost:3000`
- API: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`
- Liveness: `http://localhost:8000/health`
- Database readiness: `http://localhost:8000/ready`

Compose starts PostgreSQL and Redis, waits for their health checks, starts the API, applies Alembic migrations in the backend image entrypoint, and then starts the Nginx-served frontend after API readiness.

## 9. CI and validation layers

The repository CI includes:
- backend pytest suite and migration checks;
- frontend component tests and production build;
- Docker image build and Compose runtime smoke checks;
- API readiness and security-header checks;
- Playwright browser journeys and mobile viewport checks;
- dependency audit and secret scanning;
- backup/restore validation and workflow configuration checks.

A green CI run is evidence for the commit and checks executed in that run. It does not prove that a public production deployment, live AI/Telegram/SMTP integration, or real-user usability study has been completed.

## 10. Known limitations and next steps

1. Provision a production/staging host, domain, TLS reverse proxy, and private deployment secrets.
2. Run a release smoke test against the actual hosted environment.
3. Complete moderated usability sessions with real target creators and document anonymized findings.
4. Validate AI, Telegram, and email integrations with test accounts and provider credentials.
5. Establish pilot baselines before publishing activation, retention, or conversion claims.
6. Define operational monitoring, alerting, and a tested incident/rollback owner for production.

## 11. Keeping this document current

When changing routes, database models, environment variables, or deployment topology, update this document and the relevant API/operations docs in the same pull request. Use FastAPI's generated OpenAPI schema and Alembic migration history as implementation references.

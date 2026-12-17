# LinkQaz MVP demonstration runbook

This guide is for a short, repeatable product demonstration. It describes the
repository's documented MVP capabilities; it is not evidence of a public
production deployment.

## Before the demo

- [ ] Confirm the team has a working local environment or a verified staging URL.
- [ ] Use a test creator account and synthetic contact details only.
- [ ] Ensure the backend database is migrated and the API readiness endpoint responds.
- [ ] Keep AI bio generation optional; it requires a backend `AI_API_KEY`.
- [ ] Keep Telegram notifications optional; they require bot configuration.
- [ ] Never show passwords, bearer tokens, API keys, or real lead contact details.

For a local Compose demo, from the repository root run:

```bash
docker compose up --build
```

Open the frontend at `http://localhost:3000`. The API is at
`http://localhost:8000`; Swagger UI is at `http://localhost:8000/docs`.
Check process liveness with `/health` and database readiness with `/ready`.

## Suggested 5–7 minute walkthrough

### 1. Explain the problem (30 seconds)

Creators often share several destinations but need one compact page and a simple
way to understand engagement and receive collaboration requests.

### 2. Register and sign in (1 minute)

- Register a synthetic creator account from the frontend.
- Sign in and point out that private dashboard actions use authenticated access.
- Do not display the bearer token in the browser or presentation.

### 3. Build the creator page (1–2 minutes)

- Set the display name and bio.
- Add two or three representative links.
- Reorder or edit links if time permits.
- Publish the page.
- Open the public page at `/u/{username}` in a separate browser tab or private window.

### 4. Demonstrate click tracking (45 seconds)

- Click one of the public links.
- Explain that the redirect endpoint records the click before redirecting.
- Return to the private dashboard and show the creator's analytics summary.

### 5. Demonstrate collaboration leads (1 minute)

- Submit a test collaboration request from the public creator page.
- Return to the owner dashboard and show the lead inbox.
- Change the lead status (for example, from `new` to `contacted`).

### 6. Optional AI and Telegram integrations (1 minute)

- If an AI-compatible provider key is configured, generate an editable bio draft.
  Explain that the creator reviews and edits the draft before saving it.
- If Telegram bot settings are configured, explain or demonstrate optional lead
  notifications. Do not make either integration a dependency of the core demo.

### 7. Close with architecture and quality evidence (45 seconds)

- Frontend: React + Vite.
- API: FastAPI with JWT authentication and ownership checks.
- Data: PostgreSQL in the Compose stack; SQLite is supported for local development.
- Redis provides shared rate-limit counters in the Compose/production configuration.
- Show Swagger at `/docs`, readiness at `/ready`, and the CI checks only after
  confirming the relevant workflow run is green.

## API reference for presenters

| Capability | Endpoint |
| --- | --- |
| Register | `POST /api/v1/auth/register` |
| Sign in | `POST /api/v1/auth/login` |
| Current creator | `GET /api/v1/auth/me` |
| Public creator page | `GET /api/v1/creators/{username}` |
| Tracked redirect | `GET /r/{link_id}` |
| Creator analytics | `GET /api/v1/analytics` |
| Public collaboration request | `POST /api/v1/creators/{username}/leads` |
| Owner lead inbox | `GET /api/v1/leads` |
| Update lead status | `PATCH /api/v1/leads/{lead_id}` |
| Generate AI bio draft | `POST /api/v1/ai/generate-bio` |

Protected endpoints require `Authorization: Bearer <access_token>`.

## If something fails

- If the API is unavailable, check `/health`, then `/ready`, and inspect backend logs.
- If the database is not ready, check PostgreSQL health and apply Alembic migrations.
- If AI generation fails, skip that optional section; the rest of the MVP demo remains valid.
- If Telegram is not configured, skip notifications and demonstrate the lead inbox.
- If there is no verified staging URL, describe the product as a local/CI-tested MVP;
  do not imply that a public domain or production deployment is live.

## Demo evidence to capture

- [ ] Public creator page with synthetic profile data.
- [ ] Dashboard with sample links.
- [ ] Analytics after a tracked click.
- [ ] Lead inbox with a synthetic collaboration request.
- [ ] Green GitHub Actions run URL for the exact commit being presented.

Blur or replace any personal data, secrets, and tokens before sharing screenshots.

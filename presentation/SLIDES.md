# LinkQaz — Final Team Presentation (7 minutes)

> Presentation source. Export to PDF after the team verifies names, screenshots, live URLs, and the exact passing CI run. This Markdown file is not the required PDF.

## Slide 1 — Product and problem (0:00–0:50)
**LinkQaz: a creator page that turns a social profile visit into a useful next step.**
- Creators share content across multiple social platforms.
- Their audience needs one clear place to find important links and contact them.
- Product hypothesis: a simple creator page plus a collaboration inbox can reduce friction between discovery and inquiry.
- This is a hypothesis; customer interviews and pilot evidence are still pending.

Speaker note: explain the target segment and problem without claiming validated demand.

## Slide 2 — MVP and user journey (0:50–1:40)
- Register and sign in.
- Edit creator name and bio.
- Add, reorder, and publish links.
- Share a public page at /u/{username}.
- Track outbound link clicks.
- Receive collaboration requests in a private inbox.
- Optional AI bio draft and Telegram notification.

Speaker note: the MVP focuses on page publishing and collaboration capture, not payments or booking.

## Slide 3 — Architecture (1:40–2:35)
- React + Vite frontend served by Nginx.
- FastAPI REST backend.
- PostgreSQL database with Alembic migrations.
- JWT authentication and Argon2 password hashing.
- Optional OpenAI-compatible AI provider and Telegram Bot API.
- Docker Compose for reproducible local and CI runtime.

Speaker note: follow a browser request through the API to the database. Distinguish public routes from authenticated creator routes.

## Slide 4 — AI-assisted development and quality gates (2:35–3:30)
- AI-assisted implementation reviewed through repository changes and issue traceability.
- Backend API tests and authorization-boundary tests.
- Playwright journey: registration, sign-in, publish, tracked click, lead capture, inbox status.
- Responsive checks at 360px and 390px.
- Dependency audit and Gitleaks secret scanning.
- Component tests are being introduced; show only the latest passing run after confirming status.

Speaker note: do not describe the current project as a persisted multi-agent orchestrator or autonomous mobile-to-deploy pipeline; those requirements remain open.

## Slide 5 — Live product demo (3:30–5:10)
1. Register a demo creator or sign in with a prepared synthetic account.
2. Add a link and update the creator bio.
3. Publish the page and open /u/{username} in a private browser window.
4. Click the public link and return to the dashboard to show click analytics.
5. Submit a collaboration request and show it in the inbox.
6. Change the lead status.

Demo fallback: use screenshots or the passing Playwright trace if a live dependency is unavailable. Never show real customer data or secrets.

## Slide 6 — Reliability and security (5:10–6:05)
- PostgreSQL and API readiness checks.
- Nginx security headers and Content Security Policy.
- Python/npm dependency audit and full-history secret scan.
- PostgreSQL custom-format backup and isolated restore drill in CI.
- Remaining gaps: no provisioned production .kz domain, TLS evidence, Kubernetes, full OpenTelemetry, phone alerting, or off-site production backups.

Speaker note: a Compose CI test is not equivalent to production deployment or disaster recovery.

## Slide 7 — Results and next steps (6:05–7:00)
**Current evidence**
- Core creator flow implemented.
- CI verifies backend, frontend build, container runtime, and browser journeys on recorded commits.
- Product requirements, acceptance criteria, QA plan, competitor teardown, and recovery runbook are in the repository.

**Next**
- Complete first-time creator usability sessions and customer interviews.
- Validate the collaboration workflow with real target users.
- Provision staging and production infrastructure.
- Add stronger observability, load tests, and AI agent governance.

Close: LinkQaz has a working MVP foundation; the next milestone is validating repeated creator use and deploying it safely.

## Q&A preparation (3 minutes)
**What is genuinely different?** The collaboration inquiry workflow is the current differentiation hypothesis. It is not proven yet.

**Is the app in production?** No. The verified environment is Docker Compose and GitHub Actions; production domain and infrastructure remain unprovisioned.

**What AI is implemented?** Optional AI bio drafting via a configured OpenAI-compatible API. It produces an editable draft; it is not an autonomous engineering agent.

**What is the strongest technical evidence?** Backend ownership tests, browser E2E coverage, Compose readiness, security headers, dependency/secret scans, and the backup/restore CI drill once the latest run passes.

**What remains risky?** Customer validation, real provider configuration, production deployment, observability, load testing, and recovery controls outside CI.

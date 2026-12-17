# LinkQaz — Final Team Presentation (7 minutes)

> Presentation source for the existing `presentation/final_presentation.pdf`. Verify team member names and capture current product screenshots before presenting. Do not claim unverified interviews, paying users, production hosting, or load-test results.

## Slide 1 — Product and problem (0:00–0:50)
**LinkQaz: a creator page that turns a social profile visit into a useful next step.**
- Creators share content across multiple social platforms.
- Their audience needs one clear place to find important links and contact them.
- Product hypothesis: a simple creator page plus a collaboration inbox can reduce friction between discovery and inquiry.
- Customer interviews, paid pilots, and willingness-to-pay evidence are not yet verified.

Speaker note: explain the target segment and problem without claiming validated demand.

## Slide 2 — MVP and user journey (0:50–1:40)
- Register and sign in.
- Edit creator name and bio.
- Add, reorder, and publish links.
- Share a public page at `/u/{username}`.
- Track outbound link clicks.
- Receive collaboration requests in a private inbox.
- Optional AI bio draft and Telegram notification.

Speaker note: the MVP focuses on page publishing and collaboration capture, not payments or booking.

## Slide 3 — Architecture (1:40–2:35)
- React + Vite frontend served by Nginx.
- FastAPI REST backend.
- PostgreSQL database with Alembic migrations; SQLite for local development.
- JWT authentication and Argon2 password hashing.
- External integrations: OpenAI-compatible AI API, Telegram Bot API, and SMTP email provider.
- Docker Compose for reproducible local and CI runtime.

Speaker note: SMTP is an external provider integration, not a third HTTP API. The strict three-API requirement remains open.

## Slide 4 — AI-assisted development and quality gates (2:35–3:30)
- Changes tracked through labeled GitHub Issues and a feature branch / PR workflow.
- Backend suite: **97 tests passed** on the latest full CI run.
- Frontend: **9 component tests passed** and production build passed.
- Playwright journey: registration, sign-in, publish, tracked click, lead capture, inbox status.
- Responsive checks at 360px and 390px.
- Dependency audit, workflow YAML validation, and full-history secret scan passed.

Speaker note: cite the latest CI run [50120841161](https://github.com/zhansarakonysbai0407/Linkqaz/actions/runs/50120841161), head commit `52bbbcbb8d2a7cfb1f7aba5883cfa70056a35efd`. All six jobs completed successfully for this commit.

## Slide 5 — Live product demo (3:30–5:10)
1. Register a demo creator or sign in with a prepared synthetic account.
2. Add a link and update the creator bio.
3. Publish the page and open `/u/{username}` in a private browser window.
4. Click the public link and return to the dashboard to show click analytics.
5. Submit a collaboration request and show it in the inbox.
6. Change the lead status.

Demo fallback: use screenshots or the passing Playwright trace if a live dependency is unavailable. Never show real customer data or secrets.

## Slide 6 — Reliability and security (5:10–6:05)
- PostgreSQL and API readiness checks.
- Nginx security headers and Content Security Policy.
- Python/npm dependency audit and full-history secret scan.
- PostgreSQL custom-format backup and isolated restore drill in CI.
- SMTP, AI, and Telegram provider calls have explicit timeouts.
- Remaining gaps: no provisioned production .kz domain, TLS evidence, Kubernetes, full OpenTelemetry, phone alerting, off-site production backups, or 1K–100K load-test evidence.

Speaker note: timeouts and CI restore drills are implemented controls; they do not prove production deployment or complete provider resilience.

## Slide 7 — Results and next steps (6:05–7:00)
**Current evidence**
- Core creator flow implemented.
- Full CI passed on the recorded commit: backend, frontend, Docker Compose, migrations, backup/restore, security checks, and browser regression.
- Product requirements, acceptance criteria, QA plan, competitor teardown, and recovery runbook are in the repository.

**Next**
- Complete first-time creator usability sessions and customer interviews.
- Validate the collaboration workflow with real target users.
- Add a third qualifying external HTTP API and stronger retry/circuit-breaker behavior.
- Provision staging and production infrastructure.
- Add stronger observability and progressive load tests.

Close: LinkQaz has a working MVP foundation; the next milestone is validating repeated creator use and deploying it safely.

## Presenter resources
- [Live demo checklist](./DEMO_CHECKLIST.md)
- [English defense speaker script](./DEFENSE_SCRIPT_EN.md)

## Q&A preparation (3 minutes)
**What is genuinely different?** The collaboration inquiry workflow is the current differentiation hypothesis. It is not proven yet.

**Is the app in production?** No. The verified environment is Docker Compose and GitHub Actions; production domain and infrastructure remain unprovisioned.

**What AI is implemented?** Optional AI bio drafting via a configured OpenAI-compatible API. It produces an editable draft; it is not an autonomous engineering agent.

**Which external integrations exist?** An OpenAI-compatible AI API, Telegram Bot API, and SMTP email provider. Strictly speaking, only two are HTTP API integrations; a third qualifying API is still needed for the rubric.

**What is the strongest technical evidence?** Backend tests, browser E2E coverage, Compose readiness, security headers, dependency/secret scans, and the backup/restore CI drill on the cited CI run.

**What remains risky?** Customer validation, third qualifying API, provider resilience, production deployment, observability, load testing, and recovery controls outside CI.

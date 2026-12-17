# LinkQaz MVP Acceptance Criteria

## Product outcome

A creator can create an account, publish a public profile, manage destination links, understand tracked link activity, and receive collaboration requests from visitors. The MVP is a creator landing-page and lead-capture product; payment processing, booking, custom domains, and advanced commerce are not represented as shipped capabilities.

## Functional acceptance criteria

| ID | Capability | Acceptance criterion | Verification |
| --- | --- | --- | --- |
| AC-01 | Registration | A visitor can register with display name, unique username, email, and password and receives an authenticated session. | Backend tests; Playwright creator journey |
| AC-02 | Login/logout | A creator can sign in, sign out, and receives a clear error for invalid credentials. | Backend tests; Playwright creator journey |
| AC-03 | Profile editing | An authenticated creator can update their display name and bio; another creator cannot edit it. | API ownership tests; dashboard |
| AC-04 | Link management | A creator can add, edit, reorder, and remove their own links. | Backend tests; dashboard |
| AC-05 | Publishing | A creator can publish a page; the public route displays published profile data without requiring login. | Backend tests; Playwright creator journey |
| AC-06 | Draft privacy | Draft or unknown creator pages are not exposed as public profiles. | Backend tests; manual browser check |
| AC-07 | Redirect tracking | Public links route through the redirect endpoint and record click activity before redirecting to the configured destination. | Backend tests; Playwright analytics assertion |
| AC-08 | Analytics isolation | A creator sees only their own click summary, can filter by date range, and can export the filtered results as CSV. | Backend authorization tests; dashboard |
| AC-09 | Lead capture | A visitor can submit a valid collaboration request from a public creator page and sees success feedback. | Backend tests; Playwright creator journey |
| AC-10 | Lead inbox | The owner can list their own leads, save private notes, update validated lead statuses, and filter by status/date; other creators cannot access them. | Backend authorization tests; Playwright creator journey |
| AC-11 | AI bio assistance | An authenticated creator can request an editable bio draft when an AI provider is configured; failure is reported clearly when unavailable. | Backend tests/manual provider check |
| AC-12 | Telegram settings | An authenticated creator can save or remove their own Telegram destination; bot credentials remain server-side. | Backend ownership tests; manual integration check |
| AC-13 | Responsive experience | Core dashboard and public profile states fit tested 360px and 390px viewports without horizontal overflow. | Playwright mobile layout suite |
| AC-14 | Operational health | The process health endpoint and database readiness endpoint report their distinct states. | Docker Compose CI smoke test |
| AC-15 | Data recovery | A PostgreSQL custom-format backup can be validated and restored into an isolated target database. | Docker Compose backup/restore CI drill |
| AC-16 | QR code | A published creator can generate and download a QR code that encodes the exact public profile URL. | Playwright browser test and manual scan |

## Non-functional acceptance criteria

- Authentication secrets and provider credentials are supplied through environment configuration and are not committed to the repository.
- Protected API operations enforce creator ownership at the backend boundary.
- The production frontend build completes in CI.
- Python and npm dependency audits and full-history secret scanning pass.
- Docker Compose can build and start the API, database, and frontend; migrations complete and readiness succeeds.
- CI browser tests cover the critical creator journey and tested mobile widths.
- A release candidate must have no unresolved P0/P1 defects.

## Explicitly out of MVP scope

The following are not acceptance requirements for the current baseline and must not be claimed as shipped without separate implementation and evidence:
- Payment checkout, digital product delivery, or booking.
- Custom .kz domain provisioning and public production hosting.
- Kubernetes, managed cloud infrastructure, full OpenTelemetry, and phone alerting.
- 100,000-user load-test results.
- Verified user interviews, external-user adoption, paid conversions, or signed pilot commitments.

## Current evidence status

Automated evidence is linked to GitHub Actions and the test plan in docs/qa/QA_TEST_PLAN.md. Manual checks, real external integrations, and production hosting checks must be completed against the actual target environment before release. Passing CI does not imply that every manual or production criterion has been met.

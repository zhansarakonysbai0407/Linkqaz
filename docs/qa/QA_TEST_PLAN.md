# LinkQaz QA Test Plan

## 1. Purpose and scope

This plan defines how to verify the LinkQaz creator MVP before a demo or release. It covers account access, profile publishing, link management, click attribution, collaboration leads, analytics, Telegram settings, responsive layout, API readiness, security controls, and database recovery.

The automated suites provide repeatable regression evidence. Manual checks in this document remain a checklist; they must be performed and recorded against the actual target environment before being described as completed.

## 2. Test environments

| Environment | Purpose | Data |
| --- | --- | --- |
| Local Docker Compose | Full-stack integration and demo rehearsal | Disposable test accounts and PostgreSQL volume |
| GitHub Actions | Automated regression on commits and pull requests | Ephemeral CI database |
| Staging (when provisioned) | Release candidate and external integration checks | Synthetic accounts only; no real customer data |

Use synthetic emails and non-sensitive profile content. Never copy production tokens, personal data, or backups into test artifacts.

## 3. Automated coverage

| Area | Automated proof | Expected result |
| --- | --- | --- |
| Backend API | `backend/tests/` | Authentication, profile/link CRUD, public page, redirects, leads, analytics and ownership rules pass |
| Frontend build | `npm run build` | Vite production bundle builds |
| Frontend components | `npm run test:unit` | Public profile, lead form, unavailable state, and dashboard auth states pass |
| Browser journey | `npm run test:e2e` | Registration/login, publish, tracked link click, lead submission and inbox status update pass |
| Mobile layout | Playwright at 360px and 390px | No horizontal document overflow in tested dashboard/public-page states |
| Database migrations | Alembic upgrade in CI | Schema upgrades to latest revision |
| Compose smoke | Docker Compose CI | Database and API become healthy; frontend serves security headers |
| Dependency security | pip-audit and npm audit | No findings at configured severity threshold |
| Secret scanning | Gitleaks full-history scan | No detected credentials in repository history |
| Backup/restore | Compose PostgreSQL round-trip | Archive validates and restores into isolated database |

## 4. Manual release checklist

### Account and access
- [ ] Register with a new email and valid username.
- [ ] Attempt duplicate email and duplicate username; confirm safe, understandable errors.
- [ ] Sign out and sign in with correct credentials.
- [ ] Sign in with incorrect credentials; confirm no token is stored.
- [ ] Confirm expired/invalid token returns the user to sign-in.
- [ ] Confirm creator A cannot read or modify creator B's private links, analytics, leads, or Telegram settings.

### Creator page and links
- [ ] Update display name and bio; reload and verify persistence.
- [ ] Generate an AI bio only when an API key is configured; review/edit before saving.
- [ ] Add, edit, reorder, and remove links.
- [ ] Publish a page and open its public URL in a logged-out browser.
- [ ] Confirm draft and unknown profiles are not publicly exposed.
- [ ] Open a public link and confirm the browser reaches the intended destination.
- [ ] Confirm click totals increment once for the tested redirect.

### Analytics
- [ ] Filter click totals by start and end date.
- [ ] Export the currently selected analytics range as CSV and verify the downloaded rows match the dashboard.
- [ ] Confirm analytics endpoints reject unauthenticated access and never include another creator's links.

### Collaboration requests
- [ ] Submit a valid request from a public profile.
- [ ] Confirm the owner sees the request in their inbox.
- [ ] Change status through new, contacted, qualified, archived, and closed.
- [ ] Save, edit, and clear a private internal note; confirm it is never shown on the public page.
- [ ] Filter the inbox by status and date range; clear filters and confirm the full list returns.
- [ ] Try invalid email, too-short message, and honeypot field behavior.
- [ ] Confirm a visitor cannot list or modify another creator's leads.

### Responsive and accessibility
- [ ] Check 360px, 390px, tablet, and desktop widths.
- [ ] Navigate forms and buttons using keyboard only.
- [ ] Confirm labels are associated with inputs and errors are announced.
- [ ] Check focus visibility, text contrast, and zoom at 200%.
- [ ] Check public page and dashboard in current Chrome, Firefox, and Safari where available.

### Operations and recovery
- [ ] Confirm `/health` reports process liveness and `/ready` reports database readiness.
- [ ] Stop the database and confirm readiness becomes unhealthy without exposing secrets.
- [ ] Create a backup and verify restrictive file permissions.
- [ ] Restore to an isolated database and verify schema plus representative records.
- [ ] Confirm logs do not contain passwords, bearer tokens, API keys, or lead message content unnecessarily.

## 5. Defect severity

| Severity | Definition | Release response |
| --- | --- | --- |
| P0 Critical | Data loss, cross-account data exposure, authentication bypass, service unavailable | Block release; fix immediately |
| P1 High | Core creator journey blocked, lead loss, broken publishing or redirects | Block release |
| P2 Medium | Important workflow degraded with workaround | Fix or explicitly accept before release |
| P3 Low | Cosmetic issue or minor usability improvement | Record and prioritize |

## 6. Evidence and exit criteria

For each release candidate, retain:
- Git commit SHA and CI run URL.
- Test results and any skipped tests with reason.
- Browser/device and viewport for manual checks.
- Defect links and resolution status.
- Backup/restore drill result for the tested environment.

Release readiness requires all blocking automated checks to pass, no open P0/P1 defects, authorization tests to pass, and the manual release checklist to be completed or explicitly marked not tested. A passing CI run is not evidence that staging deployment, real external integrations, or production recovery have been tested.

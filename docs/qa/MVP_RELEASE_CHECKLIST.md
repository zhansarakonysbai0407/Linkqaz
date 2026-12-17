# MVP release and manual smoke-test checklist

## Purpose

Use this checklist after starting LinkQaz locally or deploying a release candidate. Automated CI is necessary but does not replace a browser check against the actual environment.

## 1. Before testing

- [ ] In GitHub Actions, confirm checks are attached to the exact pull-request head commit; a successful run on another commit is not evidence for this candidate.

- [ ] Confirm the exact branch and commit being tested.
- [ ] Confirm Docker Desktop / Docker Engine is running.
- [ ] For a shared environment, use non-example secrets and a dedicated test database.
- [ ] Confirm optional provider credentials are either configured for a deliberate integration test or left disabled.
- [ ] Never use a real user's password or production personal data in a test run.

## 2. Start the local stack

From the repository root:

```bash
docker compose up --build -d
docker compose ps
docker compose logs --tail=100 backend
```

Expected services: `db`, `redis`, `backend`, and `frontend`. Wait until the database and API health checks report healthy.

Check endpoints:

```bash
curl -i http://localhost:8000/health
curl -i http://localhost:8000/ready
curl -I http://localhost:3000
```

Expected: liveness and readiness return HTTP 200; frontend returns a successful HTTP response. If readiness fails, inspect backend and database logs before continuing.

## 3. Core creator journey

Use a new test email and a unique test username.

- [ ] Open the frontend at `http://localhost:3000`.
- [ ] Register a test creator.
- [ ] Sign out and sign in again.
- [ ] Edit display name and bio.
- [ ] Add two links using safe test destinations.
- [ ] Reorder the links and confirm the public order changes.
- [ ] Publish the creator page.
- [ ] Open `/u/{username}` in a private/incognito window.
- [ ] Confirm the public page shows the profile and active links.
- [ ] Confirm an unpublished or unknown username is not exposed as a public page.

## 4. Tracking and analytics

- [ ] Open a public link through the LinkQaz page.
- [ ] Confirm the browser redirects to the configured destination.
- [ ] Return to the authenticated dashboard.
- [ ] Confirm the click count increases.
- [ ] Apply a date filter and confirm the selected range is reflected.
- [ ] Export CSV and inspect that the downloaded file has a header row and expected data.
- [ ] Sign in as a second test creator and confirm the first creator's analytics are not visible.

## 5. Collaboration lead journey

- [ ] Submit a valid test collaboration request from the public page.
- [ ] Confirm a success message appears.
- [ ] Open the authenticated lead inbox and find the request.
- [ ] Add an internal note and reload to confirm it persists.
- [ ] Change the lead status and confirm it persists.
- [ ] Test invalid input and confirm a clear validation response.
- [ ] Confirm a second creator cannot read or modify the first creator's lead.

## 6. Optional integrations

Only run these checks when the relevant provider configuration is intentionally available.

- [ ] AI bio generation returns an editable draft.
- [ ] AI provider failure is shown clearly and does not publish or overwrite the profile.
- [ ] Telegram notification reaches the configured test chat after a test lead.
- [ ] Email verification / password-reset flow works with a test mailbox.
- [ ] Provider tokens remain server-side and are not visible in frontend network responses or repository files.

## 7. Mobile and accessibility spot checks

- [ ] Check public page and dashboard at 360px width.
- [ ] Check public page and dashboard at 390px width.
- [ ] Confirm there is no horizontal page overflow.
- [ ] Complete key actions using keyboard navigation.
- [ ] Confirm form fields have visible labels and validation messages are understandable.

## 8. Shutdown and cleanup

```bash
docker compose down
```

This preserves named volumes. To delete local database and Redis data as well, use `docker compose down -v` only when you are certain the local test data is disposable.

## 9. Record actual results

Do not mark a checkbox complete based only on reading this document. Record:

| Field | Value |
| --- | --- |
| Date / tester | Pending |
| Branch / commit | Pending |
| Environment | Local / staging / production |
| Browser and version | Pending |
| Automated CI run | Link and commit SHA |
| Passed checks | Pending |
| Failed checks / reproduction | Pending |
| Known limitations | Pending |
| Release decision | Go / No-go / Needs follow-up |

A local manual smoke test and a CI run are separate evidence items. A green CI run does not establish that a production domain, TLS, provider integrations, or real-user workflows are working.

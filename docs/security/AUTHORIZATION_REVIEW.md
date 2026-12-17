# Authorization boundary review

**Scope:** creator-owned API resources in the current MVP. This document is an endpoint inventory and test map, not a third-party security audit.

## Endpoint inventory

| Endpoint | Access model | Ownership boundary |
| --- | --- | --- |
| `POST /api/v1/auth/register` | Public | Creates a new account; duplicate email/username is rejected. |
| `POST /api/v1/auth/login` | Public | Returns a token only after credential verification. |
| `GET /api/v1/auth/me` | Authenticated | Resolves the creator from the token subject. |
| `PATCH /api/v1/creators/{username}` | Authenticated | Only the matching creator can edit their profile. |
| `POST /api/v1/creators/{username}/links` | Authenticated | Only the matching creator can add links. |
| `PATCH /api/v1/creators/{username}/links/reorder` | Authenticated | Only the matching creator can reorder their links. |
| `PATCH /api/v1/creators/{username}/publish` | Authenticated | Only the matching creator can publish their page. |
| `GET /api/v1/creators/{username}` | Public | Returns only public profile fields and active links; excludes email, password hash, and Telegram destination. |
| `PATCH /api/v1/links/{link_id}`, `DELETE /api/v1/links/{link_id}` | Authenticated | Link ownership is checked before update or deletion. |
| `GET /api/v1/analytics` | Authenticated | Results are scoped to the authenticated creator. |
| `POST /api/v1/creators/{username}/leads` | Public | Visitors can submit a request only to a published creator page. |
| `GET /api/v1/leads`, `PATCH /api/v1/leads/{lead_id}` | Authenticated | Inbox and status changes are restricted to the lead owner. |
| `GET/PATCH /api/v1/creators/{username}/telegram` | Authenticated | Only the creator can read or change their notification destination. |
| `POST /api/v1/ai/generate-bio` | Authenticated | Requires a creator token; generated content is returned as a draft, not automatically published. |
| `GET /health`, `GET /ready` | Public operational probes | Expose service status only; readiness does not return connection details. |
| `GET /r/{link_id}` | Public | Redirects to the destination and records a click; it does not expose creator account data. |

## Automated negative-test coverage

The backend API test suite uses separate creator accounts and checks that:

- A creator cannot edit another creator's profile or links.
- A creator cannot change another creator's lead status.
- A creator cannot read another creator's Telegram destination.
- Analytics and lead inbox results do not include another creator's records.
- Public creator responses omit private account and integration fields.
- Protected endpoints reject missing, malformed, and expired bearer tokens.

Relevant tests live in `backend/tests/test_api.py`. Run them with:

```bash
cd backend
python -m pytest -q
```

## Known limitations / follow-up

- This review covers the current MVP routes and their tested ownership checks; it is not a formal penetration test.
- Re-run the test suite whenever a new creator-owned endpoint or model is introduced.
- Add explicit authorization tests for any future account export/deletion, scheduled publishing, lead notes, or agent write tools before enabling those features.
- Production deployment still requires HTTPS, strong deployment secrets, restricted CORS origins, and review of the actual deployed API origin.


# External integration inventory

This document records the integrations present in the current LinkQaz implementation. A configured provider is required for the corresponding feature to work; no provider credentials are stored in the repository.

## 1. AI bio generation — OpenAI-compatible Chat Completions API

- **Purpose:** Generate an editable creator bio draft from the creator's brief, language, and tone.
- **Code path:** Authenticated `POST /api/v1/ai/generate-bio` in `backend/app/main.py`.
- **Configuration:** `AI_API_KEY`, optional `AI_BASE_URL`, and `AI_MODEL` in the backend environment.
- **HTTP behavior:** Uses `httpx.AsyncClient` with a 30-second timeout. Provider responses are validated before the draft is returned; the creator must review and save it.
- **Failure behavior:** Provider/network and response parsing failures are handled as application errors. No automatic exponential retry, jitter, or circuit breaker is currently implemented.

## 2. Telegram Bot API — lead notifications

- **Purpose:** Notify a creator when a public collaboration lead is submitted.
- **Code path:** Lead notification helper in `backend/app/main.py`.
- **Configuration:** `TELEGRAM_BOT_TOKEN`; creator-specific chat IDs are stored in creator settings, with optional `TELEGRAM_CHAT_ID` fallback.
- **HTTP behavior:** Uses `httpx.AsyncClient` with an 8-second timeout.
- **Failure behavior:** Notification delivery failure is caught so a successfully stored lead is not discarded. No automatic exponential retry, jitter, or circuit breaker is currently implemented.

## 3. SMTP email provider — account verification and password reset

- **Purpose:** Deliver account verification and password-reset messages when email actions are enabled.
- **Code path:** `send_account_email` in `backend/app/main.py`, called by account email-action flows.
- **Configuration:** `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_USE_TLS`, and `EMAIL_VERIFICATION_REQUIRED`.
- **Transport behavior:** Uses Python's SMTP/SMTP_SSL client with a 10-second socket timeout and optional STARTTLS or implicit TLS.
- **Failure behavior:** SMTP errors propagate to the calling flow; no retry queue, exponential backoff, or circuit breaker is currently implemented.

## Important grading distinction

The repository currently has **two HTTP API integrations (AI provider and Telegram Bot API) plus one SMTP email-provider integration**. SMTP is a real external service integration, but it is not a third HTTP API. Therefore, do not claim that the strict requirement of three non-trivial external APIs is fully satisfied until a third qualifying API is implemented and tested.

## Reliability gaps

- Add bounded retries with exponential backoff and jitter only for safe/idempotent operations.
- Add circuit-breaker or equivalent fail-fast behavior for repeated provider failures.
- Keep provider calls mocked in CI; tests must not depend on live third-party networks.
- Add idempotency protection before retrying any operation that could create duplicate side effects.
- Keep credentials server-side and never include tokens, email action links, or private chat identifiers in logs.

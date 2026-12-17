# Agent and contributor guidance

## Project principles

- Build LinkQaz as an AI-powered creator hub for Kazakhstan.
- Keep the MVP small, testable, accessible, and deployable.
- Never commit API keys, passwords, tokens, or real user personal data.
- Do not claim that integrations, pilots, load tests, or production deployments exist unless they have actually been completed and evidenced.

## Engineering rules

- Backend: Python 3.11+, FastAPI, typed request/response models.
- Frontend: React + Vite; keep components small and accessible.
- Expose API changes through FastAPI schemas so OpenAPI stays current.
- Validate all external input and return useful HTTP errors.
- Add tests for behavior before marking a feature complete.
- Use environment variables for configuration; keep safe local defaults.
- Document commands and operational assumptions in README or runbooks.

## Definition of done

A task is complete only when:
1. The implementation is committed.
2. Relevant automated tests pass (or the limitation is explicitly recorded).
3. API or user-facing behavior is documented.
4. No secrets or fabricated validation evidence are included.

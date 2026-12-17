# Backend API CI verification report

## Scope

This report records the automated backend verification actually executed by GitHub Actions. It does not claim a manual API review against a locally running or production deployment.

## Recorded run

- Workflow: LinkQaz CI
- Run: [#50127343032](https://github.com/zhansarakonysbai0407/Linkqaz/actions/runs/50127343032)
- Pull request: [#80 — OpenAPI contract exporter](https://github.com/zhansarakonysbai0407/Linkqaz/pull/80)
- Tested commit: `35cb60be394857dd81daef8bd8e14819dbb9d551`
- Job: **Backend tests**
- Result: **Passed**
- Python: 3.12
- Pytest result: **99 passed, 4 warnings**
- Migration check: `alembic upgrade head` completed successfully against the CI SQLite database.

## What this run verified

- Existing authentication, creator profile, links, analytics, lead, AI, privacy, rate-limit, and validation regression tests.
- OpenAPI route/method and operation-ID regression tests.
- Migration history and clean-database migration chain.
- The new OpenAPI YAML exporter deterministic-output tests.

The pytest command was `python -m pytest -q` from the backend directory. The CI log reported 99 passing tests and no test failures.

## Warnings observed

Four warnings were reported:
- One Starlette deprecation warning about using `httpx` with `starlette.testclient`.
- Alembic deprecation warnings because `backend/alembic.ini` does not yet define `path_separator`.

These warnings did not fail the test job. They should be reviewed in a separate maintenance change rather than hidden or treated as test failures.

## Limitations

- This run is automated CI on the pull-request commit, not a local interactive test by a human.
- It does not prove a public production deployment or third-party AI, Telegram, or SMTP integrations.
- The full workflow's Docker runtime, frontend, and dependency-audit jobs are tracked separately from this backend job.

## Reproduction

From the repository root:

```bash
cd backend
python -m pip install -r requirements.txt
alembic upgrade head
python -m pytest -q
```

Do not put real user data, credentials, or access tokens in test logs or issue comments.

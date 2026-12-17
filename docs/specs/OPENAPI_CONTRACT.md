# Versioned OpenAPI contract

FastAPI remains the source of truth for the LinkQaz API schema. The committed
`openapi.yaml` is a reviewable snapshot used to detect accidental API drift.

## Regenerate after changing API routes or Pydantic models

From the repository root:

```bash
cd backend
python -m pip install -r requirements.txt
python scripts/openapi_contract.py --write
python -m pytest tests/test_openapi_contract.py -q
git add ../docs/specs/openapi.yaml
git commit -m "docs(api): update OpenAPI contract"
```

## Verify without modifying files

From the `backend` directory:

```bash
python scripts/openapi_contract.py --check
python -m pytest tests/test_openapi_contract.py -q
```

The check regenerates the schema in memory and compares its deterministic YAML
representation byte-for-byte with the committed file. It exits non-zero when
the file is missing or stale.

## Environment and secrets

The exporter rejects OpenAPI `servers` entries so deployment-specific hostnames
are not committed into the contract. Runtime URLs belong in environment
configuration. The generated schema contains API paths and Pydantic schemas;
never add credentials, tokens, or real user data to descriptions or examples.

## CI

The backend CI job should run `python scripts/openapi_contract.py --check`
after dependencies are installed and before the pytest suite. Keep the existing
route/method and unique-operation-ID regression tests enabled as a complementary
check: the snapshot detects any schema drift, while those tests provide focused
failure messages for critical endpoints.

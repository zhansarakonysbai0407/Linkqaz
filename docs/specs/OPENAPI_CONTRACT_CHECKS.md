# OpenAPI contract checks

The FastAPI application is the current source of truth for the API schema. Its OpenAPI document is generated from the registered routes and Pydantic request/response models.

Run the regression checks from the backend directory:

```bash
python -m pytest tests/test_openapi_contract.py -q
```

The tests verify:
- The generated document declares OpenAPI 3.x and includes API metadata.
- Core authentication, creator profile, links, analytics, leads, and AI routes remain present with expected HTTP methods.
- Every generated operation ID is unique.

These checks catch accidental route/operation removals and basic schema regressions. They do not yet generate a separately committed client SDK or validate a frontend-generated client against the schema.

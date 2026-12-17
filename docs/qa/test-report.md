# LinkQaz — Backend QA Test Report

## 1. Test Overview

**Project:** LinkQaz  
**Test type:** Backend API automated testing  
**Testing framework:** Pytest  
**HTTP testing client:** FastAPI TestClient  
**Python version:** 3.12.16  
**Test date:** December 17, 2026

## 2. Test Environment

Tests were executed in a Python virtual environment.

Dependencies were installed using:

```bash
pip install -r requirements.txt
```

Test command:

```bash
python -m pytest tests/ -v
```

## 3. Test Results

**Total tests:** 5  
**Passed:** 5  
**Failed:** 0  
**Warnings:** 1

| Test | Result |
|---|---|
| Registration, login and current creator profile | PASSED |
| Creator links require owner authentication | PASSED |
| Duplicate username or email registration is rejected | PASSED |
| Login with an incorrect password is rejected | PASSED |
| A creator cannot manage another creator's links | PASSED |

## 4. Warning

One deprecation warning was reported:

`StarletteDeprecationWarning`

The warning concerns the use of `httpx` with `starlette.testclient`.

All five tests passed despite this warning. The compatibility warning should be reviewed in a future dependency update.

## 5. Conclusion

The existing backend automated test suite completed successfully.

All five available tests passed. The results confirm that the tested authentication, registration, and link ownership operations work as expected under the test environment.

This report covers only the existing automated tests. It does not represent complete application security, performance, or production testing.

## 6. Future QA Improvements

- Add tests for public creator profiles.
- Add tests for publishing and unpublishing profiles.
- Add tests for link creation, editing, and deletion.
- Add input validation and error handling tests.
- Review the Starlette and HTTPX compatibility warning.
- Add frontend end-to-end tests.
## Manual QA — December 17, 2026

Environment: Local Docker Compose  
Frontend: `http://localhost:8081`

| Test scenario | Result | Notes |
|---|---|---|
| User registration | PASS | Test account created successfully |
| Login / authenticated access | PASS | User could access the profile editor after registration |
| Add a link | PASS | Instagram link was saved |
| Publish creator profile | PASS | API returned `is_published: true` |
| Public profile page | PASS | `/khassanova` opened successfully |
| Analytics | NOT IMPLEMENTED / NOT AVAILABLE | No analytics section found |
| Lead capture | NOT IMPLEMENTED / NOT AVAILABLE | No contact form found |

### Limitations

- Link click analytics were not available in the tested MVP.
- Lead capture functionality was not available in the tested MVP.
- Mobile browser testing and external integrations were not verified.

These results describe the local environment tested on December 17, 2026.
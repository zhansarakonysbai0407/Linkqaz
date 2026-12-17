"""Regression checks for the FastAPI OpenAPI contract."""

from app.main import app


def test_openapi_document_is_valid_openapi_3():
    schema = app.openapi()

    assert schema["openapi"].startswith("3.")
    assert schema["info"]["title"]
    assert schema["info"]["version"]


def test_openapi_contains_core_product_routes():
    paths = app.openapi()["paths"]

    required_routes = {
        "/api/v1/auth/register": {"post"},
        "/api/v1/auth/login": {"post"},
        "/api/v1/auth/verify-email/request": {"post"},
        "/api/v1/auth/verify-email/confirm": {"post"},
        "/api/v1/auth/password-reset/request": {"post"},
        "/api/v1/auth/password-reset/confirm": {"post"},
        "/api/v1/auth/me": {"get"},
        "/api/v1/account/export": {"get"},
        "/api/v1/account": {"delete"},
        "/api/v1/creators/{username}": {"get"},
        "/api/v1/creators/{username}/links": {"post"},
        "/api/v1/creators/{username}/categories/rename": {"patch"},
        "/api/v1/links/{link_id}": {"patch", "delete"},
        "/api/v1/analytics": {"get"},
        "/api/v1/leads": {"get"},
        "/api/v1/ai/generate-bio": {"post"},
        "/api/v1/ai/audit": {"get"},
    }

    for path, methods in required_routes.items():
        assert path in paths, f"Missing OpenAPI route: {path}"
        actual_methods = {method.lower() for method in paths[path]}
        assert methods <= actual_methods, (
            f"{path} is missing methods: {sorted(methods - actual_methods)}"
        )


def test_openapi_operation_ids_are_unique():
    operation_ids = [
        operation["operationId"]
        for path_item in app.openapi()["paths"].values()
        for operation in path_item.values()
        if isinstance(operation, dict) and "operationId" in operation
    ]

    assert len(operation_ids) == len(set(operation_ids))

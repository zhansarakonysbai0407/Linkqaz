import pytest\nfrom sqlalchemy import func, select

from app.database import Base, Creator
from test_api import TestingSessionLocal, client, test_engine


@pytest.fixture(autouse=True)\ndef reset_validation_database():\n    Base.metadata.drop_all(bind=test_engine)\n    Base.metadata.create_all(bind=test_engine)\n    yield\n\n\ndef _creator_count() -> int:
    with TestingSessionLocal() as db:
        return db.scalar(select(func.count()).select_from(Creator))


def _assert_validation_error(response):
    assert response.status_code == 422
    body = response.json()
    assert isinstance(body, dict)
    assert "detail" in body
    assert isinstance(body["detail"], list)


def test_registration_missing_required_fields_returns_validation_error_without_writing():
    before = _creator_count()

    response = client.post(
        "/api/v1/auth/register",
        json={"email": "missing@example.com", "username": "missing_fields"},
    )

    _assert_validation_error(response)
    assert _creator_count() == before


def test_registration_malformed_email_returns_validation_error_without_writing():
    before = _creator_count()

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "not-an-email",
            "password": "valid-password-123",
            "username": "bad_email",
            "display_name": "Bad Email",
        },
    )

    _assert_validation_error(response)
    assert _creator_count() == before


def test_analytics_rejects_malformed_dates_with_stable_validation_shape():
    from test_api import register_user

    token = register_user()
    response = client.get(
        "/api/v1/analytics",
        params={"start_date": "not-a-date"},
        headers={"Authorization": f"Bearer {token}"},
    )

    _assert_validation_error(response)


def test_analytics_rejects_reversed_date_range_without_server_error():
    from tests.test_api import register_user

    token = register_user()
    response = client.get(
        "/api/v1/analytics",
        params={"start_date": "2026-12-10", "end_date": "2026-12-01"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422
    assert response.json() == {"detail": "start_date must be on or before end_date"}


def test_unknown_redirect_resource_returns_safe_not_found_response():
    response = client.get("/r/999999", follow_redirects=False)

    assert response.status_code == 404
    assert response.json() == {"detail": "Link not found"}

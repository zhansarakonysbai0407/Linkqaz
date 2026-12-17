import pytest
import jwt
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import JWT_ALGORITHM, JWT_SECRET, app, resolve_jwt_secret

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)


def override_get_db():
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield


def register_user(email="creator@example.com", username="creator_one"):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "correct-horse-battery",
            "username": username,
            "display_name": "Creator One",
        },
    )
    assert response.status_code == 201
    return response.json()["access_token"]


def test_register_login_and_current_creator():
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}

    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["username"] == "creator_one"

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "CREATOR@example.com", "password": "correct-horse-battery"},
    )
    assert login.status_code == 200
    assert login.json()["token_type"] == "bearer"


def test_creator_links_require_owner_authentication():
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    payload = {"title": "Portfolio", "url": "https://example.com", "position": 0}

    unauthorized = client.post("/api/v1/creators/creator_one/links", json=payload)
    assert unauthorized.status_code == 401

    created = client.post(
        "/api/v1/creators/creator_one/links", json=payload, headers=headers
    )
    assert created.status_code == 201
    link_id = created.json()["id"]

    published = client.patch(
        "/api/v1/creators/creator_one/publish", headers=headers
    )
    assert published.status_code == 200
    public_page = client.get("/api/v1/creators/creator_one")
    assert public_page.status_code == 200
    assert len(public_page.json()["links"]) == 1

    deleted = client.delete(f"/api/v1/links/{link_id}", headers=headers)
    assert deleted.status_code == 204


def test_registration_rejects_duplicate_username_or_email():
    register_user()
    duplicate = client.post(
        "/api/v1/auth/register",
        json={
            "email": "another@example.com",
            "password": "correct-horse-battery",
            "username": "creator_one",
            "display_name": "Another Creator",
        },
    )
    assert duplicate.status_code == 409


def test_login_rejects_wrong_password():
    register_user()
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "creator@example.com", "password": "not-the-password"},
    )
    assert response.status_code == 401



def test_creator_cannot_manage_another_creators_links():
    owner_token = register_user("owner@example.com", "owner_user")
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    created = client.post(
        "/api/v1/creators/owner_user/links",
        json={"title": "Site", "url": "https://example.com", "position": 0},
        headers=owner_headers,
    )
    link_id = created.json()["id"]

    other_token = register_user("other@example.com", "other_user")
    other_headers = {"Authorization": f"Bearer {other_token}"}
    denied = client.delete(f"/api/v1/links/{link_id}", headers=other_headers)
    assert denied.status_code == 403



def test_creator_can_update_own_profile_and_public_page():
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}

    updated = client.patch(
        "/api/v1/creators/creator_one",
        json={"display_name": "Creator Updated", "bio": "Designer based in Almaty."},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["display_name"] == "Creator Updated"
    assert updated.json()["bio"] == "Designer based in Almaty."

    published = client.patch("/api/v1/creators/creator_one/publish", headers=headers)
    assert published.status_code == 200
    public_page = client.get("/api/v1/creators/creator_one")
    assert public_page.status_code == 200
    assert public_page.json()["bio"] == "Designer based in Almaty."


def test_creator_profile_update_is_owner_only_and_validated():
    owner_token = register_user("owner@example.com", "owner_user")
    other_token = register_user("other@example.com", "other_user")

    denied = client.patch(
        "/api/v1/creators/owner_user",
        json={"bio": "Not my profile"},
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert denied.status_code == 403

    invalid = client.patch(
        "/api/v1/creators/owner_user",
        json={"display_name": ""},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert invalid.status_code == 422

    unauthenticated = client.patch(
        "/api/v1/creators/owner_user",
        json={"bio": "No token"},
    )
    assert unauthenticated.status_code == 401



def test_creator_can_edit_own_link_but_not_another_creators_link():
    owner_token = register_user("owner@example.com", "owner_user")
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    created = client.post(
        "/api/v1/creators/owner_user/links",
        json={"title": "Old title", "url": "https://old.example.com", "position": 0},
        headers=owner_headers,
    )
    assert created.status_code == 201
    link_id = created.json()["id"]

    updated = client.patch(
        f"/api/v1/links/{link_id}",
        json={"title": "New title", "url": "https://new.example.com", "position": 1},
        headers=owner_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "New title"
    assert updated.json()["url"] == "https://new.example.com"

    other_token = register_user("other@example.com", "other_user")
    denied = client.patch(
        f"/api/v1/links/{link_id}",
        json={"title": "Hijacked", "url": "https://attacker.example.com", "position": 0},
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert denied.status_code == 403


def test_null_profile_fields_do_not_overwrite_existing_values():
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    before = client.get("/api/v1/auth/me", headers=headers).json()

    updated = client.patch(
        "/api/v1/creators/creator_one",
        json={"display_name": None, "bio": None},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["display_name"] == before["display_name"]
    assert updated.json()["bio"] == before["bio"]



def test_public_link_redirect_records_click_and_creator_can_view_analytics():
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post(
        "/api/v1/creators/creator_one/links",
        json={"title": "Portfolio", "url": "https://portfolio.example.com", "position": 0},
        headers=headers,
    )
    assert created.status_code == 201
    link_id = created.json()["id"]

    first_click = client.get(f"/r/{link_id}", follow_redirects=False)
    assert first_click.status_code == 307
    assert first_click.headers["location"] == "https://portfolio.example.com"

    second_click = client.get(f"/r/{link_id}", follow_redirects=False)
    assert second_click.status_code == 307

    analytics = client.get("/api/v1/analytics", headers=headers)
    assert analytics.status_code == 200
    assert analytics.json()["total_clicks"] == 2
    assert analytics.json()["links"] == [
        {"link_id": link_id, "title": "Portfolio", "clicks": 2}
    ]


def test_analytics_are_private_and_unknown_links_do_not_redirect():
    token = register_user()
    unauthorized = client.get("/api/v1/analytics")
    assert unauthorized.status_code == 401

    unknown = client.get("/r/99999", follow_redirects=False)
    assert unknown.status_code == 404

    other_token = register_user("other@example.com", "other_user")
    own_analytics = client.get(
        "/api/v1/analytics",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert own_analytics.status_code == 200
    assert own_analytics.json() == {"total_clicks": 0, "links": []}



def test_creator_can_reorder_all_active_links_and_invalid_orders_are_rejected():
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    link_ids = []
    for title, url in [
        ("First", "https://first.example.com"),
        ("Second", "https://second.example.com"),
        ("Third", "https://third.example.com"),
    ]:
        response = client.post(
            "/api/v1/creators/creator_one/links",
            json={"title": title, "url": url, "position": len(link_ids)},
            headers=headers,
        )
        assert response.status_code == 201
        link_ids.append(response.json()["id"])

    reordered = client.patch(
        "/api/v1/creators/creator_one/links/reorder",
        json={"link_ids": [link_ids[2], link_ids[0], link_ids[1]]},
        headers=headers,
    )
    assert reordered.status_code == 200
    assert [item["id"] for item in reordered.json()["links"]] == [
        link_ids[2], link_ids[0], link_ids[1]
    ]

    duplicate = client.patch(
        "/api/v1/creators/creator_one/links/reorder",
        json={"link_ids": [link_ids[0], link_ids[0], link_ids[2]]},
        headers=headers,
    )
    assert duplicate.status_code == 422

    incomplete = client.patch(
        "/api/v1/creators/creator_one/links/reorder",
        json={"link_ids": [link_ids[0]]},
        headers=headers,
    )
    assert incomplete.status_code == 422


def test_health_endpoint_returns_liveness_status():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "linkqaz-api"}


def test_readiness_endpoint_returns_ready_when_database_is_available():
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "service": "linkqaz-api"}


def test_readiness_endpoint_returns_503_without_leaking_database_errors():
    from sqlalchemy.exc import SQLAlchemyError

    class BrokenDatabase:
        def execute(self, statement):
            raise SQLAlchemyError("private connection details")

    def failing_database():
        yield BrokenDatabase()

    app.dependency_overrides[get_db] = failing_database
    try:
        response = client.get("/ready")
    finally:
        app.dependency_overrides[get_db] = override_get_db

    assert response.status_code == 503
    assert response.json() == {"detail": "Database is not ready"}


def test_link_input_is_trimmed_and_blank_titles_are_rejected():
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}

    created = client.post(
        "/api/v1/creators/creator_one/links",
        json={"title": "  Portfolio  ", "url": "  https://example.com/path  ", "position": 0},
        headers=headers,
    )
    assert created.status_code == 201
    assert created.json()["title"] == "Portfolio"
    assert created.json()["url"] == "https://example.com/path"

    blank_title = client.post(
        "/api/v1/creators/creator_one/links",
        json={"title": "   ", "url": "https://example.com", "position": 1},
        headers=headers,
    )
    assert blank_title.status_code == 422

    invalid_url = client.post(
        "/api/v1/creators/creator_one/links",
        json={"title": "Invalid", "url": "javascript:alert(1)", "position": 1},
        headers=headers,
    )
    assert invalid_url.status_code == 422



def test_login_rejects_out_of_range_request_fields():
    too_short_password = client.post(
        "/api/v1/auth/login",
        json={"email": "creator@example.com", "password": "short"},
    )
    assert too_short_password.status_code == 422

    too_long_password = client.post(
        "/api/v1/auth/login",
        json={"email": "creator@example.com", "password": "p" * 129},
    )
    assert too_long_password.status_code == 422

    too_long_email = client.post(
        "/api/v1/auth/login",
        json={"email": f"{'a' * 245}@example.com", "password": "correct-horse-battery"},
    )
    assert too_long_email.status_code == 422


def test_cors_origin_parser_trims_values_and_uses_safe_fallback():
    from app.main import parse_cors_origins

    assert parse_cors_origins(" https://app.example.kz, https://admin.example.kz , ") == [
        "https://app.example.kz",
        "https://admin.example.kz",
    ]
    assert parse_cors_origins(" ,  ") == ["http://localhost:5173"]
    assert parse_cors_origins(None) == ["http://localhost:5173"]



@pytest.mark.parametrize(
    "secret",
    [None, "", "short", "replace-with-" + "x" * 40],
)
def test_production_jwt_secret_must_be_strong(secret):
    with pytest.raises(RuntimeError, match="at least 32 characters"):
        resolve_jwt_secret(secret, "production")


def test_strong_production_jwt_secret_is_accepted():
    secret = "s" * 48
    assert resolve_jwt_secret(secret, "production") == secret


def test_development_jwt_secret_fallback_is_preserved():
    assert resolve_jwt_secret(None, "development") == (
        "local-development-secret-change-before-deploy"
    )



def test_ai_bio_generation_requires_authentication():
    response = client.post(
        "/api/v1/ai/generate-bio",
        json={"brief": "I create travel videos and share local guides."},
    )
    assert response.status_code == 401


def test_ai_bio_generation_requires_provider_configuration(monkeypatch):
    token = register_user()
    monkeypatch.delenv("AI_API_KEY", raising=False)
    response = client.post(
        "/api/v1/ai/generate-bio",
        json={"brief": "I create travel videos and share local guides."},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 503
    assert "AI_API_KEY" in response.json()["detail"]
    audit = client.get("/api/v1/ai/audit", headers={"Authorization": f"Bearer {token}"})
    assert audit.status_code == 200
    assert audit.json()[0]["status"] == "failed"


def test_ai_bio_generation_validates_brief():
    token = register_user()
    response = client.post(
        "/api/v1/ai/generate-bio",
        json={"brief": "short"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422


def test_ai_bio_generation_returns_provider_result(monkeypatch):
    import app.main as main_module

    token = register_user()
    monkeypatch.setenv("AI_API_KEY", "test-key")

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": {"content": "Travel creator sharing local stories."}}]}

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, *args, **kwargs):
            return FakeResponse()

    monkeypatch.setattr(main_module.httpx, "AsyncClient", FakeClient)
    response = client.post(
        "/api/v1/ai/generate-bio",
        json={"brief": "I create travel videos and share local guides.", "language": "English", "tone": "warm and friendly"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["bio"] == "Travel creator sharing local stories."
    assert response.json()["prompt_version"] == "bio-v1.0.0"
    assert response.json()["requires_confirmation"] is True

    audit = client.get("/api/v1/ai/audit", headers={"Authorization": f"Bearer {token}"})
    assert audit.status_code == 200
    assert audit.json()[0]["action_name"] == "generate_bio_draft"
    assert audit.json()[0]["status"] == "succeeded"
    assert audit.json()[0]["confirmation_required"] is True
    assert audit.json()[0]["prompt_version"] == "bio-v1.0.0"
    assert "brief" not in audit.json()[0]
    assert "bio" not in audit.json()[0]

    stranger_token = register_user(email="audit-stranger@example.com", username="audit_stranger")
    stranger_audit = client.get(
        "/api/v1/ai/audit",
        headers={"Authorization": f"Bearer {stranger_token}"},
    )
    assert stranger_audit.status_code == 200
    assert stranger_audit.json() == []


def test_public_lead_capture_and_owner_inbox():
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    assert client.patch("/api/v1/creators/creator_one/publish", headers=headers).status_code == 200
    created = client.post(
        "/api/v1/creators/creator_one/leads",
        json={"name": "Aigerim", "email": "aigerim@example.com", "message": "I would like to discuss a collaboration."},
    )
    assert created.status_code == 201
    assert created.json()["status"] == "new"
    inbox = client.get("/api/v1/leads", headers=headers)
    assert inbox.status_code == 200
    assert len(inbox.json()) == 1
    assert inbox.json()[0]["email"] == "aigerim@example.com"


def test_leads_require_published_creator_and_valid_fields():
    register_user()
    unpublished = client.post(
        "/api/v1/creators/creator_one/leads",
        json={"name": "Aigerim", "email": "aigerim@example.com", "message": "Let's collaborate please."},
    )
    assert unpublished.status_code == 404
    token = register_user(email="second@example.com", username="second_creator")
    client.patch("/api/v1/creators/second_creator/publish", headers={"Authorization": f"Bearer {token}"})
    invalid_email = client.post(
        "/api/v1/creators/second_creator/leads",
        json={"name": "Aigerim", "email": "not-an-email", "message": "Let's collaborate please."},
    )
    assert invalid_email.status_code == 422


def test_lead_owner_isolation_and_status_updates():
    owner_token = register_user()
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    client.patch("/api/v1/creators/creator_one/publish", headers=owner_headers)
    created = client.post(
        "/api/v1/creators/creator_one/leads",
        json={"name": "Aigerim", "email": "aigerim@example.com", "message": "Interested in a partnership."},
    )
    lead_id = created.json()["id"]
    stranger_token = register_user(email="other@example.com", username="other_user")
    forbidden = client.patch(
        f"/api/v1/leads/{lead_id}", json={"status": "closed"},
        headers={"Authorization": f"Bearer {stranger_token}"},
    )
    assert forbidden.status_code == 403
    updated = client.patch(
        f"/api/v1/leads/{lead_id}", json={"status": "contacted"}, headers=owner_headers
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "contacted"


def test_lead_honeypot_does_not_store_submission():
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    client.patch("/api/v1/creators/creator_one/publish", headers=headers)
    response = client.post(
        "/api/v1/creators/creator_one/leads",
        json={"name": "Bot", "email": "bot@example.com", "message": "This is a bot message.", "website": "spam.example"},
    )
    assert response.status_code == 201
    assert response.json()["id"] == 0
    assert client.get("/api/v1/leads", headers=headers).json() == []


def test_telegram_notification_is_optional_and_sent_after_lead_save(monkeypatch):
    import app.main as main_module

    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    client.patch("/api/v1/creators/creator_one/publish", headers=headers)
    calls = []

    class FakeResponse:
        def raise_for_status(self):
            return None

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, json):
            calls.append((url, json))
            return FakeResponse()

    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-bot-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "12345")
    monkeypatch.setattr(main_module.httpx, "AsyncClient", FakeClient)

    response = client.post(
        "/api/v1/creators/creator_one/leads",
        json={"name": "Aigerim", "email": "aigerim@example.com", "message": "Let's work together on a campaign."},
    )
    assert response.status_code == 201
    assert len(calls) == 1
    assert "bot12345" not in calls[0][0]
    assert "bottest-bot-token" in calls[0][0]
    assert "aigerim@example.com" in calls[0][1]["text"]


def test_telegram_failure_does_not_discard_saved_lead(monkeypatch):
    import httpx
    import app.main as main_module

    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    client.patch("/api/v1/creators/creator_one/publish", headers=headers)

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, *args, **kwargs):
            raise httpx.ConnectError("Telegram is unavailable")

    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-bot-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "12345")
    monkeypatch.setattr(main_module.httpx, "AsyncClient", FakeClient)

    response = client.post(
        "/api/v1/creators/creator_one/leads",
        json={"name": "Aigerim", "email": "aigerim@example.com", "message": "Let's work together on a campaign."},
    )
    assert response.status_code == 201
    assert len(client.get("/api/v1/leads", headers=headers).json()) == 1


def test_openapi_contract_covers_public_and_private_lead_endpoints():
    schema = client.get("/openapi.json").json()
    paths = schema["paths"]

    public_lead = paths["/api/v1/creators/{username}/leads"]["post"]
    private_inbox = paths["/api/v1/leads"]["get"]
    status_update = paths["/api/v1/leads/{lead_id}"]["patch"]

    assert public_lead["responses"]["201"]["description"]
    assert "security" not in public_lead
    assert private_inbox["security"]
    assert status_update["security"]
    assert "LeadCreate" in schema["components"]["schemas"]
    assert "LeadRead" in schema["components"]["schemas"]


def test_public_creator_response_contract_does_not_expose_private_fields():
    schema = client.get("/openapi.json").json()
    creator_schema = schema["components"]["schemas"]["CreatorRead"]
    properties = creator_schema["properties"]

    assert {"username", "display_name", "bio", "is_published", "links"} <= set(properties)
    assert "email" not in properties
    assert "password_hash" not in properties
    assert "telegram_chat_id" not in properties


def test_expired_and_malformed_bearer_tokens_are_rejected():
    register_user()
    expired = jwt.encode(
        {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(seconds=1)},
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    for token in (expired, "not-a-valid-jwt"):
        response = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 401


def test_telegram_notification_is_disabled_without_configuration(monkeypatch):
    import app.main as main_module

    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    client.patch("/api/v1/creators/creator_one/publish", headers=headers)
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)

    class UnexpectedClient:
        def __init__(self, *args, **kwargs):
            raise AssertionError("Telegram client must not be created without configuration")

    monkeypatch.setattr(main_module.httpx, "AsyncClient", UnexpectedClient)
    response = client.post(
        "/api/v1/creators/creator_one/leads",
        json={"name": "Aigerim", "email": "aigerim@example.com", "message": "Let's discuss a collaboration."},
    )
    assert response.status_code == 201
    assert len(client.get("/api/v1/leads", headers=headers).json()) == 1


def test_ai_provider_failure_returns_safe_gateway_error(monkeypatch):
    import httpx
    import app.main as main_module

    token = register_user()
    monkeypatch.setenv("AI_API_KEY", "test-key")

    class FakeResponse:
        def raise_for_status(self):
            raise httpx.ConnectError("provider unavailable")

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, *args, **kwargs):
            return FakeResponse()

    monkeypatch.setattr(main_module.httpx, "AsyncClient", FakeClient)
    response = client.post(
        "/api/v1/ai/generate-bio",
        json={"brief": "I create travel videos and share local guides."},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 502
    assert response.json()["detail"] == "The AI provider could not generate a bio. Please try again."

def test_creator_telegram_settings_are_private_and_owner_managed():
    owner_token = register_user()
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    current = client.get("/api/v1/creators/creator_one/telegram", headers=owner_headers)
    assert current.status_code == 200
    assert current.json()["chat_id"] is None

    saved = client.patch(
        "/api/v1/creators/creator_one/telegram",
        json={"chat_id": " @linkqaz_test "},
        headers=owner_headers,
    )
    assert saved.status_code == 200
    assert saved.json()["chat_id"] == "@linkqaz_test"

    stranger_token = register_user(email="stranger@example.com", username="stranger_user")
    forbidden = client.patch(
        "/api/v1/creators/creator_one/telegram",
        json={"chat_id": "@another_chat"},
        headers={"Authorization": f"Bearer {stranger_token}"},
    )
    assert forbidden.status_code == 403

def test_telegram_lead_notification_uses_creator_chat_setting(monkeypatch):
    import app.main as main_module

    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    client.patch("/api/v1/creators/creator_one/publish", headers=headers)
    client.patch(
        "/api/v1/creators/creator_one/telegram",
        json={"chat_id": "@creator_private_channel"},
        headers=headers,
    )
    calls = []

    class FakeResponse:
        def raise_for_status(self):
            return None

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, json):
            calls.append(json)
            return FakeResponse()

    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "@shared_fallback")
    monkeypatch.setattr(main_module.httpx, "AsyncClient", FakeClient)

    response = client.post(
        "/api/v1/creators/creator_one/leads",
        json={"name": "Aigerim", "email": "aigerim@example.com", "message": "Let's discuss a campaign."},
    )
    assert response.status_code == 201
    assert calls[0]["chat_id"] == "@creator_private_channel"


def test_analytics_data_is_isolated_between_creators():
    owner_token = register_user("owner@example.com", "owner_user")
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    created = client.post(
        "/api/v1/creators/owner_user/links",
        json={"title": "Owner link", "url": "https://owner.example.com", "position": 0},
        headers=owner_headers,
    )
    assert created.status_code == 201
    assert client.get(f"/r/{created.json()['id']}", follow_redirects=False).status_code == 307

    stranger_token = register_user("stranger@example.com", "stranger_user")
    stranger_analytics = client.get(
        "/api/v1/analytics",
        headers={"Authorization": f"Bearer {stranger_token}"},
    )
    assert stranger_analytics.status_code == 200
    assert stranger_analytics.json() == {"total_clicks": 0, "links": []}


def test_telegram_settings_cannot_be_read_by_another_creator():
    owner_token = register_user("owner@example.com", "owner_user")
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    saved = client.patch(
        "/api/v1/creators/owner_user/telegram",
        json={"chat_id": "@private_creator_chat"},
        headers=owner_headers,
    )
    assert saved.status_code == 200

    stranger_token = register_user("stranger@example.com", "stranger_user")
    forbidden = client.get(
        "/api/v1/creators/owner_user/telegram",
        headers={"Authorization": f"Bearer {stranger_token}"},
    )
    assert forbidden.status_code == 403


def test_creator_lead_inbox_only_returns_owned_leads():
    owner_token = register_user("owner@example.com", "owner_user")
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    client.patch("/api/v1/creators/owner_user/publish", headers=owner_headers)
    submitted = client.post(
        "/api/v1/creators/owner_user/leads",
        json={
            "name": "Visitor",
            "email": "visitor@example.com",
            "message": "Please contact me about a project.",
        },
    )
    assert submitted.status_code == 201
    assert len(client.get("/api/v1/leads", headers=owner_headers).json()) == 1

    stranger_token = register_user("stranger@example.com", "stranger_user")
    stranger_inbox = client.get(
        "/api/v1/leads",
        headers={"Authorization": f"Bearer {stranger_token}"},
    )
    assert stranger_inbox.status_code == 200
    assert stranger_inbox.json() == []

def test_creator_can_save_private_lead_notes_and_extended_statuses():
    owner_token = register_user()
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    client.patch("/api/v1/creators/creator_one/publish", headers=owner_headers)
    created = client.post(
        "/api/v1/creators/creator_one/leads",
        json={
            "name": "Aigerim",
            "email": "aigerim@example.com",
            "message": "I would like to discuss a creator partnership.",
        },
    )
    lead_id = created.json()["id"]

    note = client.patch(
        f"/api/v1/leads/{lead_id}",
        json={"internal_notes": "  Follow up next Tuesday about campaign scope.  "},
        headers=owner_headers,
    )
    assert note.status_code == 200
    assert note.json()["internal_notes"] == "Follow up next Tuesday about campaign scope."
    assert note.json()["status"] == "new"

    qualified = client.patch(
        f"/api/v1/leads/{lead_id}",
        json={"status": "qualified"},
        headers=owner_headers,
    )
    assert qualified.status_code == 200
    assert qualified.json()["status"] == "qualified"
    assert qualified.json()["internal_notes"] == "Follow up next Tuesday about campaign scope."

    stranger_token = register_user(email="notes-stranger@example.com", username="notes_stranger")
    forbidden = client.patch(
        f"/api/v1/leads/{lead_id}",
        json={"internal_notes": "Attempt to read or overwrite private notes"},
        headers={"Authorization": f"Bearer {stranger_token}"},
    )
    assert forbidden.status_code == 403

    inbox = client.get("/api/v1/leads", headers=owner_headers)
    assert inbox.json()[0]["internal_notes"] == "Follow up next Tuesday about campaign scope."

    public_profile = client.get("/api/v1/creators/creator_one")
    assert public_profile.status_code == 200
    assert "internal_notes" not in public_profile.json()


def test_lead_status_rejects_unknown_values_and_empty_updates():
    owner_token = register_user()
    headers = {"Authorization": f"Bearer {owner_token}"}
    client.patch("/api/v1/creators/creator_one/publish", headers=headers)
    created = client.post(
        "/api/v1/creators/creator_one/leads",
        json={
            "name": "Aigerim",
            "email": "aigerim@example.com",
            "message": "Please contact me about a creator partnership.",
        },
    )
    lead_id = created.json()["id"]

    invalid = client.patch(
        f"/api/v1/leads/{lead_id}",
        json={"status": "not-a-status"},
        headers=headers,
    )
    assert invalid.status_code == 422

    empty = client.patch(
        f"/api/v1/leads/{lead_id}",
        json={},
        headers=headers,
    )
    assert empty.status_code == 422

def test_analytics_date_filters_and_csv_export():
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post(
        "/api/v1/creators/creator_one/links",
        json={"title": "Portfolio", "url": "https://example.com/portfolio", "position": 0},
        headers=headers,
    )
    assert created.status_code == 201
    link_id = created.json()["id"]
    clicked = client.get(f"/r/{link_id}", follow_redirects=False)
    assert clicked.status_code == 307

    today = datetime.now(timezone.utc).date().isoformat()
    filtered = client.get(
        f"/api/v1/analytics?start_date={today}&end_date={today}",
        headers=headers,
    )
    assert filtered.status_code == 200
    assert filtered.json()["total_clicks"] == 1
    assert filtered.json()["links"][0]["clicks"] == 1

    future = client.get(
        "/api/v1/analytics?start_date=2099-01-01",
        headers=headers,
    )
    assert future.status_code == 200
    assert future.json()["total_clicks"] == 0
    assert future.json()["links"][0]["clicks"] == 0

    invalid_range = client.get(
        "/api/v1/analytics?start_date=2026-12-18&end_date=2026-12-17",
        headers=headers,
    )
    assert invalid_range.status_code == 422

    exported = client.get(
        f"/api/v1/analytics/export?start_date={today}&end_date={today}",
        headers=headers,
    )
    assert exported.status_code == 200
    assert "text/csv" in exported.headers["content-type"]
    assert "attachment; filename=" in exported.headers["content-disposition"]
    assert "link_id,link_title,clicks,start_date,end_date" in exported.text
    assert f"{link_id},Portfolio,1,{today},{today}" in exported.text

    unauthorized = client.get("/api/v1/analytics/export")
    assert unauthorized.status_code == 401


def test_link_categories_are_normalized_and_exposed_on_public_creator_page():
    token = register_user(email="categories@example.com", username="category_creator")
    headers = {"Authorization": f"Bearer {token}"}
    portfolio = client.post(
        "/api/v1/creators/category_creator/links",
        json={"title": "Portfolio", "url": "https://example.com/work", "position": 0, "category": "  Work  "},
        headers=headers,
    )
    social = client.post(
        "/api/v1/creators/category_creator/links",
        json={"title": "Instagram", "url": "https://instagram.com/example", "position": 1, "category": "Social"},
        headers=headers,
    )
    uncategorized = client.post(
        "/api/v1/creators/category_creator/links",
        json={"title": "Website", "url": "https://example.com", "position": 2},
        headers=headers,
    )
    assert portfolio.status_code == social.status_code == uncategorized.status_code == 201
    assert portfolio.json()["category"] == "Work"
    assert uncategorized.json()["category"] is None

    updated = client.patch(
        f"/api/v1/links/{social.json()['id']}",
        json={"title": "Instagram", "url": "https://instagram.com/example", "position": 1, "category": "Community"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["category"] == "Community"

    client.patch("/api/v1/creators/category_creator/publish", headers=headers)
    public = client.get("/api/v1/creators/category_creator")
    assert public.status_code == 200
    assert [link["category"] for link in public.json()["links"]] == ["Work", "Community", None]


def test_link_category_rejects_overlong_value():
    token = register_user(email="longcategory@example.com", username="longcategory")
    response = client.post(
        "/api/v1/creators/longcategory/links",
        json={"title": "Portfolio", "url": "https://example.com", "category": "x" * 41},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422


def test_creator_can_rename_all_owned_links_in_a_category():
    owner_token = register_user(email="rename-owner@example.com", username="rename_owner")
    other_token = register_user(email="rename-other@example.com", username="rename_other")
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    other_headers = {"Authorization": f"Bearer {other_token}"}
    for username, headers, title in [
        ("rename_owner", owner_headers, "Portfolio"),
        ("rename_owner", owner_headers, "Case study"),
        ("rename_other", other_headers, "Private link"),
    ]:
        response = client.post(
            f"/api/v1/creators/{username}/links",
            json={"title": title, "url": "https://example.com/" + title.lower().replace(" ", "-"), "category": "Work"},
            headers=headers,
        )
        assert response.status_code == 201

    renamed = client.patch(
        "/api/v1/creators/rename_owner/categories/rename",
        json={"old_category": " Work ", "new_category": "Projects"},
        headers=owner_headers,
    )
    assert renamed.status_code == 200
    assert renamed.json() == {"updated_links": 2, "category": "Projects"}

    client.patch("/api/v1/creators/rename_owner/publish", headers=owner_headers)
    client.patch("/api/v1/creators/rename_other/publish", headers=other_headers)
    owner_page = client.get("/api/v1/creators/rename_owner")
    other_page = client.get("/api/v1/creators/rename_other")
    assert [item["category"] for item in owner_page.json()["links"]] == ["Projects", "Projects"]
    assert other_page.json()["links"][0]["category"] == "Work"


def test_creator_cannot_rename_another_creators_categories():
    owner_token = register_user(email="rename-a@example.com", username="rename_a")
    other_token = register_user(email="rename-b@example.com", username="rename_b")
    response = client.patch(
        "/api/v1/creators/rename_b/categories/rename",
        json={"old_category": "Work", "new_category": "Projects"},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert response.status_code == 403


def test_creator_can_select_a_valid_public_theme_and_invalid_theme_is_rejected():
    token = register_user(email="theme@example.com", username="theme_creator")
    headers = {"Authorization": f"Bearer {token}"}
    updated = client.patch(
        "/api/v1/creators/theme_creator",
        json={"theme": "ocean"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["theme"] == "ocean"

    client.patch("/api/v1/creators/theme_creator/publish", headers=headers)
    public = client.get("/api/v1/creators/theme_creator")
    assert public.status_code == 200
    assert public.json()["theme"] == "ocean"

    invalid = client.patch(
        "/api/v1/creators/theme_creator",
        json={"theme": "untrusted-css"},
        headers=headers,
    )
    assert invalid.status_code == 422


def test_scheduled_and_expired_links_are_hidden_from_public_page_and_redirects():
    token = register_user(email="schedule@example.com", username="schedule_creator")
    headers = {"Authorization": f"Bearer {token}"}
    future = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
    past = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()

    scheduled = client.post(
        "/api/v1/creators/schedule_creator/links",
        json={"title": "Scheduled", "url": "https://example.com/scheduled", "publish_at": future},
        headers=headers,
    )
    expired = client.post(
        "/api/v1/creators/schedule_creator/links",
        json={"title": "Expired", "url": "https://example.com/expired", "expires_at": past},
        headers=headers,
    )
    active = client.post(
        "/api/v1/creators/schedule_creator/links",
        json={"title": "Active", "url": "https://example.com/active"},
        headers=headers,
    )
    assert scheduled.status_code == expired.status_code == active.status_code == 201

    client.patch("/api/v1/creators/schedule_creator/publish", headers=headers)
    public = client.get("/api/v1/creators/schedule_creator")
    assert [item["title"] for item in public.json()["links"]] == ["Active"]

    dashboard = client.get("/api/v1/auth/me", headers=headers)
    assert {item["title"] for item in dashboard.json()["links"]} == {"Scheduled", "Expired", "Active"}

    assert client.get(f"/r/{scheduled.json()['id']}", follow_redirects=False).status_code == 404
    assert client.get(f"/r/{expired.json()['id']}", follow_redirects=False).status_code == 404
    assert client.get(f"/r/{active.json()['id']}", follow_redirects=False).status_code == 307


def test_link_schedule_requires_timezone_and_valid_window():
    token = register_user(email="schedule-validation@example.com", username="schedule_validation")
    headers = {"Authorization": f"Bearer {token}"}
    naive = client.post(
        "/api/v1/creators/schedule_validation/links",
        json={"title": "Naive", "url": "https://example.com", "publish_at": "2030-01-01T10:00:00"},
        headers=headers,
    )
    assert naive.status_code == 422

    invalid_window = client.post(
        "/api/v1/creators/schedule_validation/links",
        json={
            "title": "Invalid window",
            "url": "https://example.com",
            "publish_at": "2030-01-02T10:00:00Z",
            "expires_at": "2030-01-01T10:00:00Z",
        },
        headers=headers,
    )
    assert invalid_window.status_code == 422


def test_email_verification_required_blocks_login_until_one_time_token_is_used(monkeypatch):
    monkeypatch.setenv("EMAIL_VERIFICATION_REQUIRED", "true")
    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    monkeypatch.setenv("SMTP_FROM", "no-reply@example.test")
    sent = []
    monkeypatch.setattr("app.main.send_account_email", lambda to, subject, body: sent.append((to, subject, body)))

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "verify@example.com",
            "password": "correct-horse-battery",
            "username": "verify_creator",
            "display_name": "Verify Creator",
        },
    )
    assert response.status_code == 201
    assert response.json()["verification_required"] is True
    assert response.json()["access_token"] is None
    assert len(sent) == 1

    blocked = client.post(
        "/api/v1/auth/login",
        json={"email": "verify@example.com", "password": "correct-horse-battery"},
    )
    assert blocked.status_code == 403

    raw_token = sent[0][2].split("?token=", 1)[1].split()[0]
    verified = client.post("/api/v1/auth/verify-email/confirm", json={"token": raw_token})
    assert verified.status_code == 200
    assert verified.json()["message"].startswith("Email address verified")
    assert client.post("/api/v1/auth/verify-email/confirm", json={"token": raw_token}).status_code == 400
    assert client.post(
        "/api/v1/auth/login",
        json={"email": "verify@example.com", "password": "correct-horse-battery"},
    ).status_code == 200


def test_password_reset_uses_expiring_single_use_token_and_generic_request_response(monkeypatch):
    register_user(email="reset@example.com", username="reset_creator")
    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    monkeypatch.setenv("SMTP_FROM", "no-reply@example.test")
    sent = []
    monkeypatch.setattr("app.main.send_account_email", lambda to, subject, body: sent.append((to, subject, body)))

    request = client.post("/api/v1/auth/password-reset/request", json={"email": "reset@example.com"})
    unknown = client.post("/api/v1/auth/password-reset/request", json={"email": "missing@example.com"})
    assert request.status_code == unknown.status_code == 200
    assert request.json() == unknown.json()
    assert len(sent) == 1
    raw_token = sent[0][2].split("?token=", 1)[1].split()[0]

    updated = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": raw_token, "new_password": "new-correct-horse-battery"},
    )
    assert updated.status_code == 200
    assert client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": raw_token, "new_password": "another-new-password"},
    ).status_code == 400
    assert client.post(
        "/api/v1/auth/login",
        json={"email": "reset@example.com", "password": "correct-horse-battery"},
    ).status_code == 401
    assert client.post(
        "/api/v1/auth/login",
        json={"email": "reset@example.com", "password": "new-correct-horse-battery"},
    ).status_code == 200


def test_verification_required_fails_closed_without_smtp_configuration(monkeypatch):
    monkeypatch.setenv("EMAIL_VERIFICATION_REQUIRED", "true")
    monkeypatch.delenv("SMTP_HOST", raising=False)
    monkeypatch.delenv("SMTP_FROM", raising=False)
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "no-smtp@example.com",
            "password": "correct-horse-battery",
            "username": "no_smtp_creator",
            "display_name": "No SMTP",
        },
    )
    assert response.status_code == 503


def test_public_creator_html_contains_escaped_social_preview_metadata():
    token = register_user(email="social@example.com", username="social_creator")
    headers = {"Authorization": f"Bearer {token}"}
    updated = client.patch(
        "/api/v1/creators/social_creator",
        json={
            "social_title": "A <creator> & friend",
            "social_description": "A short description for sharing.",
            "social_image_url": "https://cdn.example.com/social-preview.jpg",
        },
        headers=headers,
    )
    assert updated.status_code == 200
    client.patch("/api/v1/creators/social_creator/publish", headers=headers)

    response = client.get("/u/social_creator")
    assert response.status_code == 200
    assert 'property="og:title" content="A &lt;creator&gt; &amp; friend"' in response.text
    assert 'property="og:description" content="A short description for sharing."' in response.text
    assert 'property="og:image" content="https://cdn.example.com/social-preview.jpg"' in response.text
    assert 'name="twitter:card" content="summary_large_image"' in response.text
    assert 'src="/assets/index.js"' in response.text
    assert "email_verified" not in response.text


def test_social_preview_image_requires_https():
    token = register_user(email="social-invalid@example.com", username="social_invalid")
    response = client.patch(
        "/api/v1/creators/social_invalid",
        json={"social_image_url": "http://cdn.example.com/preview.jpg"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422


def test_unpublished_creator_does_not_expose_social_preview_html():
    register_user(email="social-draft@example.com", username="social_draft")
    response = client.get("/u/social_draft")
    assert response.status_code == 404

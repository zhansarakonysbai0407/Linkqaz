import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app import main as main_module
from app.main import app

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
    main_module._rate_limit_buckets.clear()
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
    assert public_page.json()["links"][0]["click_count"] == 0

    redirect = client.get(f"/api/v1/links/{link_id}/redirect", follow_redirects=False)
    assert redirect.status_code == 307
    assert redirect.headers["location"] == "https://example.com"

    refreshed = client.get("/api/v1/auth/me", headers=headers)
    assert refreshed.json()["links"][0]["click_count"] == 1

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



def test_creator_can_update_own_profile():
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    updated = client.patch(
        "/api/v1/creators/creator_one",
        json={"display_name": "  Creator Updated  ", "bio": "  Designer from Almaty.  "},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["display_name"] == "Creator Updated"
    assert updated.json()["bio"] == "Designer from Almaty."

    public_before_publish = client.get("/api/v1/creators/creator_one")
    assert public_before_publish.status_code == 404
    client.patch("/api/v1/creators/creator_one/publish", headers=headers)
    public_after_publish = client.get("/api/v1/creators/creator_one")
    assert public_after_publish.json()["display_name"] == "Creator Updated"
    assert public_after_publish.json()["bio"] == "Designer from Almaty."


def test_creator_profile_update_requires_owner_and_valid_data():
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    unauthorized = client.patch(
        "/api/v1/creators/creator_one",
        json={"display_name": "Changed", "bio": "Bio"},
    )
    assert unauthorized.status_code == 401

    blank_name = client.patch(
        "/api/v1/creators/creator_one",
        json={"display_name": "   ", "bio": "Bio"},
        headers=headers,
    )
    assert blank_name.status_code == 422

    too_long_bio = client.patch(
        "/api/v1/creators/creator_one",
        json={"display_name": "Valid", "bio": "x" * 501},
        headers=headers,
    )
    assert too_long_bio.status_code == 422



def test_creator_can_reorder_all_own_links():
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    link_ids = []
    for title in ["First", "Second", "Third"]:
        response = client.post(
            "/api/v1/creators/creator_one/links",
            json={"title": title, "url": "https://example.com", "position": len(link_ids)},
            headers=headers,
        )
        assert response.status_code == 201
        link_ids.append(response.json()["id"])

    reordered = client.patch(
        "/api/v1/creators/creator_one/links/order",
        json={"link_ids": [link_ids[2], link_ids[0], link_ids[1]]},
        headers=headers,
    )
    assert reordered.status_code == 200
    assert [link["id"] for link in reordered.json()["links"]] == [
        link_ids[2], link_ids[0], link_ids[1]
    ]


def test_link_reorder_rejects_missing_duplicate_and_foreign_ids():
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    first = client.post(
        "/api/v1/creators/creator_one/links",
        json={"title": "First", "url": "https://example.com", "position": 0},
        headers=headers,
    ).json()["id"]
    second = client.post(
        "/api/v1/creators/creator_one/links",
        json={"title": "Second", "url": "https://example.com", "position": 1},
        headers=headers,
    ).json()["id"]

    missing = client.patch(
        "/api/v1/creators/creator_one/links/order",
        json={"link_ids": [first]},
        headers=headers,
    )
    duplicate = client.patch(
        "/api/v1/creators/creator_one/links/order",
        json={"link_ids": [first, first]},
        headers=headers,
    )
    foreign = client.patch(
        "/api/v1/creators/creator_one/links/order",
        json={"link_ids": [first, second, 99999]},
        headers=headers,
    )
    assert missing.status_code == 422
    assert duplicate.status_code == 422
    assert foreign.status_code == 422


def test_creator_analytics_reports_totals_and_top_link():
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    link_ids = []
    for title in ["Portfolio", "Instagram", "Shop"]:
        created = client.post(
            "/api/v1/creators/creator_one/links",
            json={"title": title, "url": "https://example.com", "position": len(link_ids)},
            headers=headers,
        )
        assert created.status_code == 201
        link_ids.append(created.json()["id"])

    for link_id, visits in zip(link_ids, [2, 5, 1]):
        for _ in range(visits):
            response = client.get(
                f"/api/v1/links/{link_id}/redirect", follow_redirects=False
            )
            assert response.status_code == 307

    analytics = client.get(
        "/api/v1/creators/creator_one/analytics", headers=headers
    )
    assert analytics.status_code == 200
    body = analytics.json()
    assert body["total_clicks"] == 8
    assert [item["click_count"] for item in body["links"]] == [2, 5, 1]
    assert [item["title"] for item in body["top_links"]] == ["Instagram", "Portfolio", "Shop"]
    assert body["top_link"]["title"] == "Instagram"
    assert body["top_link"]["click_count"] == 5


def test_creator_analytics_empty_and_requires_owner():
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    empty = client.get(
        "/api/v1/creators/creator_one/analytics", headers=headers
    )
    assert empty.status_code == 200
    assert empty.json() == {"total_clicks": 0, "links": [], "top_links": [], "top_link": None}

    unauthorized = client.get("/api/v1/creators/creator_one/analytics")
    assert unauthorized.status_code == 401

    other_token = register_user("other@example.com", "other_user")
    denied = client.get(
        "/api/v1/creators/creator_one/analytics",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert denied.status_code == 403


def test_bio_suggestion_returns_mocked_draft_without_saving(monkeypatch):
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    monkeypatch.setattr("app.main.generate_bio", lambda description: "Designer and creator based in Almaty.")
    response = client.post(
        "/api/v1/creators/bio-suggestion",
        json={"description": "I design digital products and create content about technology."},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["suggested_bio"] == "Designer and creator based in Almaty."
    assert client.get("/api/v1/auth/me", headers=headers).json()["bio"] == ""


def test_bio_suggestion_requires_authentication_and_valid_context():
    unauthorized = client.post(
        "/api/v1/creators/bio-suggestion",
        json={"description": "I create useful content for people."},
    )
    assert unauthorized.status_code == 401

    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    invalid = client.post(
        "/api/v1/creators/bio-suggestion",
        json={"description": "too short"},
        headers=headers,
    )
    assert invalid.status_code == 422


def test_bio_suggestion_reports_unconfigured_provider(monkeypatch):
    from app.main import BioProviderNotConfigured

    def unavailable(_description):
        raise BioProviderNotConfigured

    monkeypatch.setattr("app.main.generate_bio", unavailable)
    token = register_user()
    response = client.post(
        "/api/v1/creators/bio-suggestion",
        json={"description": "I create educational videos about design and technology."},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 503


def test_bio_suggestion_handles_provider_failure(monkeypatch):
    from app.main import BioProviderError

    def failing(_description):
        raise BioProviderError("provider failure")

    monkeypatch.setattr("app.main.generate_bio", failing)
    token = register_user()
    response = client.post(
        "/api/v1/creators/bio-suggestion",
        json={"description": "I create educational videos about design and technology."},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 502


def test_public_creator_can_receive_and_owner_can_list_leads():
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    client.patch("/api/v1/creators/creator_one/publish", headers=headers)
    submitted = client.post(
        "/api/v1/creators/creator_one/leads",
        json={"visitor_name": "  Alex  ", "visitor_email": " ALEX@EXAMPLE.COM ", "message": "I would like to discuss a collaboration."}
    )
    assert submitted.status_code == 201, submitted.json()
    assert submitted.json()["visitor_name"] == "Alex"
    assert submitted.json()["visitor_email"] == "alex@example.com"

    inbox = client.get(
        "/api/v1/creators/creator_one/leads", headers=headers
    )
    assert inbox.status_code == 200
    assert len(inbox.json()) == 1
    assert inbox.json()[0]["message"] == "I would like to discuss a collaboration."


def test_lead_submission_rejects_unknown_and_unpublished_creators():
    unpublished = client.post(
        "/api/v1/creators/creator_one/leads",
        json={"visitor_name": "Alex", "visitor_email": "alex@example.com", "message": "Please contact me about a project."}
    )
    assert unpublished.status_code == 404, unpublished.json()

    token = register_user()
    client.patch("/api/v1/creators/creator_one/publish", headers={"Authorization": f"Bearer {token}"})
    unknown = client.post(
        "/api/v1/creators/missing_user/leads",
        json={"visitor_name": "Alex", "visitor_email": "alex@example.com", "message": "Please contact me about a project."}
    )
    assert unknown.status_code == 404


def test_lead_submission_validates_fields_and_inbox_is_private():
    token = register_user()
    owner_headers = {"Authorization": f"Bearer {token}"}
    client.patch("/api/v1/creators/creator_one/publish", headers=owner_headers)
    invalid_email = client.post(
        "/api/v1/creators/creator_one/leads",
        json={"visitor_name": "Alex", "visitor_email": "not-an-email", "message": "Please contact me about a project."}
    )
    short_message = client.post(
        "/api/v1/creators/creator_one/leads",
        json={"visitor_name": "Alex", "visitor_email": "alex@example.com", "message": "Hi"}
    )
    assert invalid_email.status_code == 422
    assert short_message.status_code == 422

    other_token = register_user("other@example.com", "other_user")
    denied = client.get(
        "/api/v1/creators/creator_one/leads",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    unauthorized = client.get("/api/v1/creators/creator_one/leads")
    assert denied.status_code == 403
    assert unauthorized.status_code == 401


def test_auth_rate_limit_returns_429_and_retry_after(monkeypatch):
    monkeypatch.setenv("AUTH_RATE_LIMIT", "2")
    monkeypatch.setenv("AUTH_RATE_WINDOW_SECONDS", "60")
    monkeypatch.setattr("app.main._rate_limit_buckets", {})
    for index in range(2):
        response = client.post(
            "/api/v1/auth/login",
            json={"email": f"missing{index}@example.com", "password": "wrong-password"},
        )
        assert response.status_code == 401

    blocked = client.post(
        "/api/v1/auth/register",
        json={"email": "blocked@example.com", "password": "correct-horse-battery", "username": "blocked_user", "display_name": "Blocked"},
    )
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) >= 1


def test_lead_rate_limit_is_separate_and_returns_retry_after(monkeypatch):
    monkeypatch.setenv("AUTH_RATE_LIMIT", "10")
    monkeypatch.setenv("LEAD_RATE_LIMIT", "1")
    monkeypatch.setenv("LEAD_RATE_WINDOW_SECONDS", "60")
    monkeypatch.setattr("app.main._rate_limit_buckets", {})
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    client.patch("/api/v1/creators/creator_one/publish", headers=headers)
    payload = {
        "visitor_name": "Taylor",
        "visitor_email": "taylor@example.com",
        "message": "I would like to learn more about your work.",
    }
    first = client.post("/api/v1/creators/creator_one/leads", json=payload)
    second = client.post("/api/v1/creators/creator_one/leads", json=payload)
    assert first.status_code == 201
    assert second.status_code == 429
    assert int(second.headers["Retry-After"]) >= 1


def test_telegram_notification_is_sent_after_lead_is_saved(monkeypatch):
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    client.patch("/api/v1/creators/creator_one/publish", headers=headers)
    configured = client.put("/api/v1/creators/creator_one/telegram", json={"chat_id": "123456789"}, headers=headers)
    assert configured.status_code == 200
    assert configured.json() == {"configured": True}
    assert "chat_id" not in client.get("/api/v1/creators/creator_one/telegram", headers=headers).json()
    captured = {}
    def fake_send(chat_id, visitor_name, visitor_email, message):
        captured.update({"chat_id": chat_id, "visitor_name": visitor_name, "visitor_email": visitor_email, "message": message})
    monkeypatch.setattr("app.main.send_telegram_notification", fake_send)
    submitted = client.post(
        "/api/v1/creators/creator_one/leads",
        json={"visitor_name": "Morgan", "visitor_email": "morgan@example.com", "message": "I would like to work together."},
    )
    assert submitted.status_code == 201
    assert captured["chat_id"] == "123456789"
    assert captured["visitor_name"] == "Morgan"
    disabled = client.delete("/api/v1/creators/creator_one/telegram", headers=headers)
    assert disabled.status_code == 204
    assert client.get("/api/v1/creators/creator_one/telegram", headers=headers).json() == {"configured": False}


def test_telegram_failure_does_not_lose_saved_lead(monkeypatch):
    from app.main import TelegramDeliveryError
    token = register_user()
    headers = {"Authorization": f"Bearer {token}"}
    client.patch("/api/v1/creators/creator_one/publish", headers=headers)
    client.put("/api/v1/creators/creator_one/telegram", json={"chat_id": "123456789"}, headers=headers)
    def failing_send(*_args):
        raise TelegramDeliveryError("simulated outage")
    monkeypatch.setattr("app.main.send_telegram_notification", failing_send)
    submitted = client.post(
        "/api/v1/creators/creator_one/leads",
        json={"visitor_name": "Morgan", "visitor_email": "morgan@example.com", "message": "I would like to work together."},
    )
    assert submitted.status_code == 201
    assert len(client.get("/api/v1/creators/creator_one/leads", headers=headers).json()) == 1


def test_telegram_missing_configuration_keeps_lead_and_settings_are_owner_only(monkeypatch):
    from app.telegram import TelegramNotConfigured, send_telegram_notification
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    with pytest.raises(TelegramNotConfigured):
        send_telegram_notification("123456789", "Morgan", "morgan@example.com", "Hello there.")
    token = register_user()
    owner_headers = {"Authorization": f"Bearer {token}"}
    client.patch("/api/v1/creators/creator_one/publish", headers=owner_headers)
    def should_not_send(*_args):
        pytest.fail("notification must stay disabled without creator Telegram settings")
    monkeypatch.setattr("app.main.send_telegram_notification", should_not_send)
    submitted = client.post(
        "/api/v1/creators/creator_one/leads",
        json={"visitor_name": "Morgan", "visitor_email": "morgan@example.com", "message": "I would like to work together."},
    )
    assert submitted.status_code == 201
    denied = client.put("/api/v1/creators/creator_one/telegram", json={"chat_id": "123456789"})
    assert denied.status_code == 401
    invalid = client.put("/api/v1/creators/creator_one/telegram", json={"chat_id": "bad"})
    assert invalid.status_code == 401

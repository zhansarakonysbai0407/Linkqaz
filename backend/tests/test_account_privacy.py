from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.database import (
    AIAuditEvent,
    Base,
    Creator,
    CreatorLead,
    CreatorLink,
    EmailActionToken,
    LinkClick,
)
from test_api import TestingSessionLocal, client, register_user, test_engine


@pytest.fixture(autouse=True)
def reset_privacy_database():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield


def _headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_account_export_contains_only_authenticated_creator_data():
    owner_token = register_user("owner@example.com", "owner_privacy")
    other_token = register_user("other@example.com", "other_privacy")
    owner_headers = _headers(owner_token)
    other_headers = _headers(other_token)

    owner_link = client.post(
        "/api/v1/creators/owner_privacy/links",
        json={"title": "Portfolio", "url": "https://example.com/portfolio", "position": 0},
        headers=owner_headers,
    )
    other_link = client.post(
        "/api/v1/creators/other_privacy/links",
        json={"title": "Private site", "url": "https://example.com/private", "position": 0},
        headers=other_headers,
    )
    assert owner_link.status_code == 201
    assert other_link.status_code == 201
    click_response = client.get(f"/r/{owner_link.json()['id']}", follow_redirects=False)
    other_click_response = client.get(f"/r/{other_link.json()['id']}", follow_redirects=False)
    assert click_response.status_code == 307
    assert other_click_response.status_code == 307

    with TestingSessionLocal() as db:
        owner = db.scalar(select(Creator).where(Creator.username == "owner_privacy"))
        owner.theme = "minimal"
        owner.telegram_chat_id = "123456789"
        db.add(AIAuditEvent(
            creator_id=owner.id,
            action_name="bio.generate",
            prompt_version="v1",
            status="succeeded",
            confirmation_required=True,
        ))
        db.add(CreatorLead(
            creator_id=1,
            name="Visitor",
            email="visitor@example.com",
            message="Please contact me about a project.",
            internal_notes="Follow up next week",
        ))
        db.commit()

    response = client.get("/api/v1/account/export", headers=owner_headers)
    assert response.status_code == 200
    assert "attachment" in response.headers["content-disposition"]
    exported = response.json()
    assert exported["profile"]["username"] == "owner_privacy"
    assert exported["profile"]["theme"] == "minimal"
    assert exported["profile"]["telegram_chat_id"] == "123456789"
    assert [item["title"] for item in exported["links"]] == ["Portfolio"]
    assert exported["links"][0]["click_timestamps"]
    assert exported["link_clicks_total"] == 1
    assert [item["action_name"] for item in exported["ai_activity"]] == ["bio.generate"]
    assert [item["email"] for item in exported["leads"]] == ["visitor@example.com"]
    assert "password_hash" not in response.text
    assert "other_privacy" not in response.text
    assert "Private site" not in response.text

    unauthorized = client.get("/api/v1/account/export")
    assert unauthorized.status_code == 401


def test_account_deletion_requires_password_confirmation_and_removes_owned_data():
    token = register_user("delete@example.com", "delete_creator")
    headers = _headers(token)
    created = client.post(
        "/api/v1/creators/delete_creator/links",
        json={"title": "Portfolio", "url": "https://example.com", "position": 0},
        headers=headers,
    )
    link_id = created.json()["id"]
    client.get(f"/r/{link_id}", follow_redirects=False)
    with TestingSessionLocal() as db:
        creator = db.scalar(select(Creator).where(Creator.username == "delete_creator"))
        db.add(CreatorLead(
            creator_id=creator.id,
            name="Visitor",
            email="visitor@example.com",
            message="Please contact me about a project.",
        ))
        db.add(EmailActionToken(
            creator_id=creator.id,
            token_hash="a" * 64,
            purpose="password_reset",
            expires_at=datetime.now(timezone.utc) + timedelta(days=1),
        ))
        db.add(AIAuditEvent(
            creator_id=creator.id,
            action_name="bio.generate",
            prompt_version="v1",
            status="succeeded",
            confirmation_required=True,
        ))
        db.commit()

    rejected = client.request(
        "DELETE",
        "/api/v1/account",
        json={"password": "incorrect-password"},
        headers=headers,
    )
    assert rejected.status_code == 400

    deleted = client.request(
        "DELETE",
        "/api/v1/account",
        json={"password": "correct-horse-battery"},
        headers=headers,
    )
    assert deleted.status_code == 204

    with TestingSessionLocal() as db:
        assert db.scalar(select(Creator).where(Creator.username == "delete_creator")) is None
        assert db.scalar(select(CreatorLink).where(CreatorLink.id == link_id)) is None
        assert db.scalar(select(LinkClick).where(LinkClick.link_id == link_id)) is None
        assert db.scalar(select(CreatorLead).where(CreatorLead.email == "visitor@example.com")) is None
        assert db.scalar(select(AIAuditEvent).where(AIAuditEvent.action_name == "bio.generate")) is None
        assert db.scalar(select(EmailActionToken).where(EmailActionToken.token_hash == "a" * 64)) is None

    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401


def test_creator_cannot_delete_account_without_authentication():
    response = client.request("DELETE", "/api/v1/account", json={"password": "correct-horse-battery"})
    assert response.status_code == 401

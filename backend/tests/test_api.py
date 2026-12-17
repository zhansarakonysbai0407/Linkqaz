from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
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


def test_creator_can_be_created_published_and_viewed():
    created = client.post(
        "/api/v1/creators",
        json={"username": "test_creator", "display_name": "Test Creator", "bio": "Hello"},
    )
    assert created.status_code == 201
    assert created.json()["username"] == "test_creator"

    hidden = client.get("/api/v1/creators/test_creator")
    assert hidden.status_code == 404

    published = client.patch("/api/v1/creators/test_creator/publish")
    assert published.status_code == 200

    visible = client.get("/api/v1/creators/test_creator")
    assert visible.status_code == 200
    assert visible.json()["display_name"] == "Test Creator"


def test_link_url_must_use_http_or_https():
    response = client.post(
        "/api/v1/creators/test_creator/links",
        json={"title": "Unsafe", "url": "javascript:alert(1)", "position": 0},
    )
    assert response.status_code == 422

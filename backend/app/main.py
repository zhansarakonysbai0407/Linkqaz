import os
import re
import time
from collections import deque
from contextlib import asynccontextmanager
from math import ceil
from threading import Lock
from datetime import datetime, timedelta, timezone
from typing import Annotated
from urllib.parse import urlparse

import jwt
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import inspect, select, text
from sqlalchemy.orm import Session, selectinload

from .database import Base, Creator, CreatorLink, CreatorLead, CreatorTelegramSettings, engine, get_db
from .ai_bio import BioProviderError, BioProviderNotConfigured, generate_bio
from .telegram import TelegramDeliveryError, TelegramNotConfigured, send_telegram_notification

load_dotenv()
JWT_SECRET = os.getenv("JWT_SECRET")
if os.getenv("APP_ENV") == "production" and (not JWT_SECRET or JWT_SECRET.startswith("replace-with-")):
    raise RuntimeError("A strong JWT_SECRET must be configured in production")
JWT_SECRET = JWT_SECRET or "local-development-secret-change-before-deploy"
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = 60
password_hash = PasswordHash.recommended()
bearer_scheme = HTTPBearer(auto_error=False)


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    # create_all does not add columns to existing tables; keep existing MVP databases compatible.
    creator_link_columns = {column["name"] for column in inspect(engine).get_columns("creator_links")}
    if "click_count" not in creator_link_columns:
        with engine.begin() as connection:
            connection.execute(
                text("ALTER TABLE creator_links ADD COLUMN click_count INTEGER NOT NULL DEFAULT 0")
            )
    yield


app = FastAPI(
    title="LinkQaz API",
    description="API for creator profiles, authentication, and public links.",
    version="0.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["*"],
)


class RegisterRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    username: str = Field(pattern=r"^[a-zA-Z0-9_]{3,40}$")
    display_name: str = Field(min_length=1, max_length=100)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized):
            raise ValueError("Enter a valid email address")
        return normalized


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LinkCreate(BaseModel):
    title: str = Field(min_length=1, max_length=80)
    url: str = Field(min_length=8, max_length=2048)
    position: int = Field(default=0, ge=0)

    @field_validator("url")
    @classmethod
    def validate_http_url(cls, value: str) -> str:
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("URL must be an absolute http or https URL")
        return value


class LinkOrderUpdate(BaseModel):
    link_ids: list[int] = Field(max_length=100)


class CreatorProfileUpdate(BaseModel):
    display_name: str = Field(min_length=1, max_length=100)
    bio: str = Field(default="", max_length=500)

    @field_validator("display_name")
    @classmethod
    def normalize_display_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Display name cannot be empty")
        return normalized

    @field_validator("bio")
    @classmethod
    def normalize_bio(cls, value: str) -> str:
        return value.strip()


class LinkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    url: str
    position: int
    is_active: bool
    click_count: int




class LeadCreate(BaseModel):
    visitor_name: str = Field(min_length=1, max_length=100)
    visitor_email: str = Field(min_length=5, max_length=255)
    message: str = Field(min_length=10, max_length=2000)

    @field_validator("visitor_name", "message")
    @classmethod
    def normalize_lead_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("This field cannot be empty")
        return normalized

    @field_validator("visitor_email")
    @classmethod
    def normalize_lead_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized):
            raise ValueError("Enter a valid email address")
        return normalized


class LeadRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    visitor_name: str
    visitor_email: str
    message: str
    created_at: str

class TelegramSettingsUpdate(BaseModel):
    chat_id: str = Field(min_length=5, max_length=64)

    @field_validator("chat_id")
    @classmethod
    def validate_chat_id(cls, value: str) -> str:
        normalized = value.strip()
        if not re.fullmatch(r"(?:-?\\d{5,20}|@[A-Za-z0-9_]{5,32})", normalized):
            raise ValueError("Enter a numeric Telegram chat ID or @channel username")
        return normalized


class TelegramSettingsRead(BaseModel):
    configured: bool
class BioSuggestionRequest(BaseModel):
    description: str = Field(min_length=20, max_length=1000)

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 20:
            raise ValueError("Please provide at least 20 characters of creator context")
        return normalized


class BioSuggestionResponse(BaseModel):
    suggested_bio: str
class LinkAnalyticsRead(BaseModel):
    id: int
    title: str
    click_count: int


class CreatorAnalyticsRead(BaseModel):
    total_clicks: int
    links: list[LinkAnalyticsRead]
    top_links: list[LinkAnalyticsRead]
    top_link: LinkAnalyticsRead | None

class CreatorRead(BaseModel):
    id: int
    username: str
    display_name: str
    bio: str
    is_published: bool
    links: list[LinkRead]


def creator_to_response(creator: Creator) -> CreatorRead:
    active_links = sorted(
        (link for link in creator.links if link.is_active),
        key=lambda link: (link.position, link.id),
    )
    return CreatorRead(
        id=creator.id,
        username=creator.username,
        display_name=creator.display_name,
        bio=creator.bio,
        is_published=creator.is_published,
        links=[LinkRead.model_validate(link) for link in active_links],
    )


def create_access_token(creator_id: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_MINUTES)
    return jwt.encode(
        {"sub": str(creator_id), "exp": expires},
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )


def get_current_creator(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> Creator:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Valid authentication token required",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        creator_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        raise unauthorized
    creator = db.get(Creator, creator_id)
    if not creator or not creator.password_hash:
        raise unauthorized
    return creator


def require_owner(creator: Creator, username: str) -> None:
    if creator.username != username.lower():
        raise HTTPException(status_code=403, detail="You can only manage your own creator page")


@app.post(
    "/api/v1/creators/bio-suggestion",
    response_model=BioSuggestionResponse,
)
def create_bio_suggestion(
    payload: BioSuggestionRequest,
    creator: Annotated[Creator, Depends(get_current_creator)],
):
    """Generate a bio draft without persisting it to the creator profile."""
    try:
        suggestion = generate_bio(payload.description)
    except BioProviderNotConfigured:
        raise HTTPException(status_code=503, detail="AI bio generation is not configured")
    except BioProviderError:
        raise HTTPException(status_code=502, detail="AI bio provider is temporarily unavailable")
    return BioSuggestionResponse(suggested_bio=suggestion)


_rate_limit_buckets: dict[tuple[str, str], deque[float]] = {}
_rate_limit_lock = Lock()


def consume_rate_limit(bucket: str, client_ip: str, limit: int, window: int) -> int | None:
    now = time.monotonic()
    key = (bucket, client_ip)
    with _rate_limit_lock:
        timestamps = _rate_limit_buckets.setdefault(key, deque())
        while timestamps and timestamps[0] <= now - window:
            timestamps.popleft()
        if len(timestamps) >= limit:
            return max(1, ceil(window - (now - timestamps[0])))
        timestamps.append(now)
    return None


@app.middleware("http")
async def apply_rate_limits(request, call_next):
    path = request.url.path
    if request.method == "POST" and path in {
        "/api/v1/auth/register",
        "/api/v1/auth/login",
    }:
        bucket = "auth"
        limit = int(os.getenv("AUTH_RATE_LIMIT", "60"))
        window = int(os.getenv("AUTH_RATE_WINDOW_SECONDS", "60"))
    elif request.method == "POST" and re.fullmatch(r"/api/v1/creators/[^/]+/leads", path):
        bucket = "lead"
        limit = int(os.getenv("LEAD_RATE_LIMIT", "10"))
        window = int(os.getenv("LEAD_RATE_WINDOW_SECONDS", "60"))
    else:
        return await call_next(request)
    client_ip = request.client.host if request.client else "unknown"
    retry_after = consume_rate_limit(bucket, client_ip, max(1, limit), max(1, window))
    if retry_after is not None:
        return JSONResponse(
            status_code=429,
            content={"detail": "Too many requests. Please try again later."},
            headers={"Retry-After": str(retry_after)},
        )
    return await call_next(request)

@app.get("/health", tags=["operations"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "linkqaz-api"}


@app.post("/api/v1/auth/register", response_model=TokenResponse, status_code=201)
def register(payload: RegisterRequest, db: Annotated[Session, Depends(get_db)]):
    username = payload.username.lower()
    existing = db.scalar(
        select(Creator).where(
            (Creator.username == username) | (Creator.email == payload.email)
        )
    )
    if existing:
        raise HTTPException(status_code=409, detail="Email or username is already registered")
    creator = Creator(
        username=username,
        email=payload.email,
        password_hash=password_hash.hash(payload.password),
        display_name=payload.display_name,
    )
    db.add(creator)
    db.commit()
    db.refresh(creator)
    return TokenResponse(access_token=create_access_token(creator.id))


@app.post("/api/v1/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Annotated[Session, Depends(get_db)]):
    email = payload.email.strip().lower()
    creator = db.scalar(select(Creator).where(Creator.email == email))
    if not creator or not creator.password_hash or not password_hash.verify(
        payload.password, creator.password_hash
    ):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return TokenResponse(access_token=create_access_token(creator.id))


@app.get("/api/v1/auth/me", response_model=CreatorRead)
def get_me(creator: Annotated[Creator, Depends(get_current_creator)],
           db: Annotated[Session, Depends(get_db)]):
    creator = db.scalar(
        select(Creator).options(selectinload(Creator.links)).where(Creator.id == creator.id)
    )
    return creator_to_response(creator)


@app.get("/api/v1/creators/{username}", response_model=CreatorRead)
def get_creator(username: str, db: Annotated[Session, Depends(get_db)]):
    creator = db.scalar(
        select(Creator).options(selectinload(Creator.links)).where(
            Creator.username == username.lower(), Creator.is_published.is_(True)
        )
    )
    if not creator:
        raise HTTPException(status_code=404, detail="Published creator not found")
    return creator_to_response(creator)


@app.get(
    "/api/v1/creators/{username}/telegram",
    response_model=TelegramSettingsRead,
)
def get_telegram_settings(
    username: str,
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    require_owner(creator, username)
    configured = db.scalar(
        select(CreatorTelegramSettings.id).where(CreatorTelegramSettings.creator_id == creator.id)
    ) is not None
    return TelegramSettingsRead(configured=configured)


@app.put(
    "/api/v1/creators/{username}/telegram",
    response_model=TelegramSettingsRead,
)
def update_telegram_settings(
    username: str,
    payload: TelegramSettingsUpdate,
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    require_owner(creator, username)
    settings = db.scalar(
        select(CreatorTelegramSettings).where(CreatorTelegramSettings.creator_id == creator.id)
    )
    if settings:
        settings.chat_id = payload.chat_id
    else:
        db.add(CreatorTelegramSettings(creator_id=creator.id, chat_id=payload.chat_id))
    db.commit()
    return TelegramSettingsRead(configured=True)


@app.delete(
    "/api/v1/creators/{username}/telegram",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_telegram_settings(
    username: str,
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    require_owner(creator, username)
    settings = db.scalar(
        select(CreatorTelegramSettings).where(CreatorTelegramSettings.creator_id == creator.id)
    )
    if settings:
        db.delete(settings)
        db.commit()

@app.post(
    "/api/v1/creators/{username}/leads",
    response_model=LeadRead,
    status_code=status.HTTP_201_CREATED,
)
def submit_creator_lead(
    username: str,
    payload: LeadCreate,
    db: Annotated[Session, Depends(get_db)],
):
    """Accept a visitor inquiry for a published creator page."""
    creator = db.scalar(
        select(Creator).where(
            Creator.username == username.lower(),
            Creator.is_published.is_(True),
        )
    )
    if not creator:
        raise HTTPException(status_code=404, detail="Published creator not found")
    lead = CreatorLead(
        creator_id=creator.id,
        visitor_name=payload.visitor_name,
        visitor_email=payload.visitor_email,
        message=payload.message,
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)
    telegram_settings = db.scalar(
        select(CreatorTelegramSettings).where(CreatorTelegramSettings.creator_id == creator.id)
    )
    if telegram_settings:
        try:
            send_telegram_notification(
                telegram_settings.chat_id,
                lead.visitor_name,
                lead.visitor_email,
                lead.message,
            )
        except (TelegramNotConfigured, TelegramDeliveryError):
            # The lead is already committed; notification failure must not discard it.
            pass
    return lead


@app.get(
    "/api/v1/creators/{username}/leads",
    response_model=list[LeadRead],
)
def list_creator_leads(
    username: str,
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    """List inquiries visible only to the owning creator."""
    require_owner(creator, username)
    return list(
        db.scalars(
            select(CreatorLead)
            .where(CreatorLead.creator_id == creator.id)
            .order_by(CreatorLead.created_at.desc(), CreatorLead.id.desc())
        )
    )

@app.get(
    "/api/v1/creators/{username}/analytics",
    response_model=CreatorAnalyticsRead,
)
def get_creator_analytics(
    username: str,
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    """Return click totals for the authenticated creator active links."""
    require_owner(creator, username)
    links = list(
        db.scalars(
            select(CreatorLink)
            .where(
                CreatorLink.creator_id == creator.id,
                CreatorLink.is_active.is_(True),
            )
            .order_by(CreatorLink.position, CreatorLink.id)
        )
    )
    analytics_links = [
        LinkAnalyticsRead(id=link.id, title=link.title, click_count=link.click_count)
        for link in links
    ]
    top_links = sorted(analytics_links, key=lambda item: -item.click_count)
    top_link = top_links[0] if top_links else None
    return CreatorAnalyticsRead(
        total_clicks=sum(item.click_count for item in analytics_links),
        links=analytics_links,
        top_links=top_links,
        top_link=top_link,
    )

@app.patch("/api/v1/creators/{username}/publish", response_model=CreatorRead)
def publish_creator(
    username: str,
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    require_owner(creator, username)
    creator.is_published = True
    db.commit()
    refreshed = db.scalar(
        select(Creator).options(selectinload(Creator.links)).where(Creator.id == creator.id)
    )
    return creator_to_response(refreshed)


@app.patch("/api/v1/creators/{username}", response_model=CreatorRead)
def update_creator_profile(
    username: str,
    payload: CreatorProfileUpdate,
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    require_owner(creator, username)
    creator.display_name = payload.display_name
    creator.bio = payload.bio
    db.commit()
    refreshed = db.scalar(
        select(Creator).options(selectinload(Creator.links)).where(Creator.id == creator.id)
    )
    return creator_to_response(refreshed)


@app.post(
    "/api/v1/creators/{username}/links",
    response_model=LinkRead,
    status_code=status.HTTP_201_CREATED,
)
def add_link(
    username: str,
    payload: LinkCreate,
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    require_owner(creator, username)
    link = CreatorLink(
        creator_id=creator.id,
        title=payload.title,
        url=payload.url,
        position=payload.position,
    )
    db.add(link)
    db.commit()
    db.refresh(link)
    return link


@app.patch("/api/v1/creators/{username}/links/order", response_model=CreatorRead)
def reorder_creator_links(
    username: str,
    payload: LinkOrderUpdate,
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    require_owner(creator, username)
    active_links = list(
        db.scalars(
            select(CreatorLink).where(
                CreatorLink.creator_id == creator.id,
                CreatorLink.is_active.is_(True),
            )
        )
    )
    current_ids = {link.id for link in active_links}
    requested_ids = payload.link_ids
    if len(requested_ids) != len(set(requested_ids)) or set(requested_ids) != current_ids:
        raise HTTPException(
            status_code=422,
            detail="link_ids must contain every active link exactly once",
        )
    links_by_id = {link.id: link for link in active_links}
    for position, link_id in enumerate(requested_ids):
        links_by_id[link_id].position = position
    db.commit()
    refreshed = db.scalar(
        select(Creator).options(selectinload(Creator.links)).where(Creator.id == creator.id)
    )
    return creator_to_response(refreshed)


@app.patch("/api/v1/links/{link_id}", response_model=LinkRead)
def update_link(
    link_id: int,
    payload: LinkCreate,
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    link = db.get(CreatorLink, link_id)
    if not link:
        raise HTTPException(status_code=404, detail="Link not found")
    if link.creator_id != creator.id:
        raise HTTPException(status_code=403, detail="You cannot edit another creator's link")
    link.title = payload.title
    link.url = payload.url
    link.position = payload.position
    db.commit()
    db.refresh(link)
    return link


@app.delete("/api/v1/links/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_link(
    link_id: int,
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    link = db.get(CreatorLink, link_id)
    if not link:
        raise HTTPException(status_code=404, detail="Link not found")
    if link.creator_id != creator.id:
        raise HTTPException(status_code=403, detail="You cannot delete another creator's link")
    db.delete(link)
    db.commit()



@app.get("/api/v1/links/{link_id}/redirect", include_in_schema=True)
def track_link_click(link_id: int, db: Annotated[Session, Depends(get_db)]):
    """Count a public link visit and redirect the visitor to its destination."""
    link = db.get(CreatorLink, link_id)
    if not link or not link.is_active:
        raise HTTPException(status_code=404, detail="Link not found")
    link.click_count += 1
    destination = link.url
    db.commit()
    return RedirectResponse(url=destination, status_code=status.HTTP_307_TEMPORARY_REDIRECT)

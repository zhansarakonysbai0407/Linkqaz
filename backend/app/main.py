import csv
import io
import json
import html
import os
import re
import secrets
import smtplib
from email.message import EmailMessage
from hashlib import sha256
from contextlib import asynccontextmanager
from datetime import date, datetime, time, timedelta, timezone
from typing import Annotated
from urllib.parse import urlparse

import jwt
import httpx
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import and_, func, select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from .database import AIAuditEvent, Base, Creator, CreatorLead, CreatorLink, EmailActionToken, LinkClick, engine, get_db
from .ai_prompts import BIO_PROMPT_VERSION, BIO_SYSTEM_PROMPT, build_bio_user_prompt, normalize_bio_output
from .ai_tools import ToolAuthorizationError, authorize_ai_tool
from .rate_limit import InMemoryRateLimitStore, consume_redis, rate_limit_policy

load_dotenv()


def parse_cors_origins(raw_origins: str | None) -> list[str]:
    """Parse comma-separated CORS origins without whitespace or empty entries."""
    origins = [origin.strip() for origin in (raw_origins or "").split(",") if origin.strip()]
    return origins or ["http://localhost:5173"]
def resolve_jwt_secret(configured_secret: str | None, app_env: str | None) -> str:
    """Require a non-placeholder, sufficiently long signing secret in production."""
    is_production = (app_env or "").strip().lower() == "production"
    if is_production and (
        not configured_secret
        or not configured_secret.strip()
        or len(configured_secret) < 32
        or configured_secret.startswith("replace-with-")
    ):
        raise RuntimeError("A JWT_SECRET of at least 32 characters must be configured in production")
    return configured_secret or "local-development-secret-change-before-deploy"


JWT_SECRET = resolve_jwt_secret(os.getenv("JWT_SECRET"), os.getenv("APP_ENV"))
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = 60
password_hash = PasswordHash.recommended()
bearer_scheme = HTTPBearer(auto_error=False)


@asynccontextmanager
async def lifespan(_: FastAPI):
    app_env = os.getenv("APP_ENV", "development").strip().lower()
    redis_url = os.getenv("REDIS_URL")
    if app_env == "production" and not redis_url:
        raise RuntimeError("REDIS_URL must be configured in production for shared API rate limiting")

    app.state.rate_limit_store = InMemoryRateLimitStore()
    app.state.redis = None
    if redis_url:
        from redis.asyncio import Redis
        redis_client = Redis.from_url(redis_url, decode_responses=True)
        try:
            await redis_client.ping()
        except Exception:
            await redis_client.aclose()
            if app_env == "production":
                raise RuntimeError("Redis is required for production API rate limiting")
        else:
            app.state.redis = redis_client

    if app_env != "production":
        Base.metadata.create_all(bind=engine)
    try:
        yield
    finally:
        if app.state.redis is not None:
            await app.state.redis.aclose()


app = FastAPI(
    title="LinkQaz API",
    description="API for creator profiles, authentication, and public links.",
    version="0.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=parse_cors_origins(os.getenv("CORS_ORIGINS")),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["*"],
)

@app.middleware("http")
async def enforce_api_rate_limits(request: Request, call_next):
    if os.getenv("PYTEST_CURRENT_TEST") and not getattr(request.app.state, "enable_rate_limit_tests", False):
        return await call_next(request)
    policy = rate_limit_policy(request.method, request.url.path)
    if policy is None:
        return await call_next(request)

    bucket, limit, window_seconds = policy
    client_host = request.client.host if request.client else "unknown"
    key = "linkqaz:rate-limit:" + bucket + ":" + client_host
    redis_client = getattr(request.app.state, "redis", None)

    try:
        if redis_client is not None:
            decision = await consume_redis(redis_client, key, limit, window_seconds)
        else:
            if os.getenv("APP_ENV", "development").strip().lower() == "production":
                return JSONResponse(status_code=503, content={"detail": "Rate limiting service is unavailable"})
            store = getattr(request.app.state, "rate_limit_store", None)
            if store is None:
                store = InMemoryRateLimitStore()
                request.app.state.rate_limit_store = store
            decision = store.consume(key, limit, window_seconds)
    except Exception:
        if os.getenv("APP_ENV", "development").strip().lower() == "production":
            return JSONResponse(status_code=503, content={"detail": "Rate limiting service is unavailable"})
        store = getattr(request.app.state, "rate_limit_store", None) or InMemoryRateLimitStore()
        request.app.state.rate_limit_store = store
        decision = store.consume(key, limit, window_seconds)

    if not decision.allowed:
        return JSONResponse(
            status_code=429,
            content={"detail": "Too many requests. Please try again later."},
            headers={"Retry-After": str(decision.retry_after)},
        )
    return await call_next(request)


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


class DeleteAccountRequest(BaseModel):
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class TokenResponse(BaseModel):
    access_token: str | None = None
    token_type: str = "bearer"
    verification_required: bool = False
    message: str | None = None


class EmailActionRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class ActionTokenRequest(BaseModel):
    token: str = Field(min_length=20, max_length=200)


class PasswordResetConfirmRequest(ActionTokenRequest):
    new_password: str = Field(min_length=8, max_length=128)


class BioGenerationRequest(BaseModel):
    brief: str = Field(min_length=10, max_length=1000)
    language: str = Field(default="English", min_length=2, max_length=40)
    tone: str = Field(default="professional and friendly", min_length=3, max_length=80)


class BioGenerationResponse(BaseModel):
    bio: str
    prompt_version: str
    requires_confirmation: bool = True


class AIAuditRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    action_name: str
    prompt_version: str
    status: str
    confirmation_required: bool
    created_at: datetime




class CreatorTelegramSettingsUpdate(BaseModel):
    chat_id: str | None = Field(default=None, max_length=100)

    @field_validator("chat_id")
    @classmethod
    def normalize_chat_id(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class CreatorTelegramSettingsRead(BaseModel):
    chat_id: str | None


class LeadCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=5, max_length=255)
    message: str = Field(min_length=10, max_length=2000)
    website: str = Field(default="", max_length=200)

    @field_validator("name", "email", "message")
    @classmethod
    def trim_lead_fields(cls, value: str) -> str:
        return value.strip()

    @field_validator("email")
    @classmethod
    def validate_lead_email(cls, value: str) -> str:
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("Enter a valid email address")
        return value.lower()


class LeadRead(BaseModel):
    id: int
    name: str
    email: str
    message: str
    status: str
    internal_notes: str | None
    created_at: datetime


class LeadCreatedResponse(BaseModel):
    id: int
    status: str


class LeadUpdate(BaseModel):
    status: str | None = Field(default=None, pattern=r"^(new|contacted|qualified|archived|closed)$")
    internal_notes: str | None = Field(default=None, max_length=2000)

    @field_validator("internal_notes")
    @classmethod
    def normalize_internal_notes(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None


class LinkCreate(BaseModel):
    title: str = Field(min_length=1, max_length=80)
    url: str = Field(min_length=8, max_length=2048)
    position: int = Field(default=0, ge=0)
    category: str | None = Field(default=None, max_length=40)
    publish_at: datetime | None = None
    expires_at: datetime | None = None

    @field_validator("publish_at", "expires_at")
    @classmethod
    def require_timezone_aware_dates(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("Schedule timestamps must include a timezone")
        return value

    @model_validator(mode="after")
    def validate_schedule_window(self):
        if self.publish_at and self.expires_at and self.expires_at <= self.publish_at:
            raise ValueError("expires_at must be later than publish_at")
        return self

    @field_validator("category")
    @classmethod
    def normalize_category(cls, value: str | None) -> str | None:
        normalized = value.strip() if value is not None else ""
        return normalized or None

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Link title cannot be blank")
        return normalized

    @field_validator("url")
    @classmethod
    def validate_http_url(cls, value: str) -> str:
        normalized = value.strip()
        parsed = urlparse(normalized)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("URL must be an absolute http or https URL")
        return normalized


class CreatorProfileUpdate(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=100)
    bio: str | None = Field(default=None, max_length=500)
    theme: str | None = Field(default=None, max_length=20)
    social_title: str | None = Field(default=None, max_length=70)
    social_description: str | None = Field(default=None, max_length=200)
    social_image_url: str | None = Field(default=None, max_length=2048)

    @field_validator("theme")
    @classmethod
    def validate_theme(cls, value: str | None) -> str | None:
        if value is not None and value not in {"classic", "ocean", "sunset"}:
            raise ValueError("Theme must be classic, ocean, or sunset")
        return value

    @field_validator("social_title", "social_description")
    @classmethod
    def normalize_social_text(cls, value: str | None) -> str | None:
        normalized = value.strip() if value is not None else ""
        return normalized or None

    @field_validator("social_image_url")
    @classmethod
    def validate_social_image_url(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        normalized = value.strip()
        parsed = urlparse(normalized)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("Social preview image must be an absolute HTTPS URL")
        return normalized

    @field_validator("display_name", "bio")
    @classmethod
    def trim_profile_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip()


class LinkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    url: str
    category: str | None = None
    publish_at: datetime | None = None
    expires_at: datetime | None = None
    position: int
    is_active: bool


class LinkCategoryRename(BaseModel):
    old_category: str = Field(min_length=1, max_length=40)
    new_category: str = Field(min_length=1, max_length=40)

    @field_validator("old_category", "new_category")
    @classmethod
    def normalize_category_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Category name cannot be blank")
        return normalized


class LinkOrderUpdate(BaseModel):
    link_ids: list[int] = Field(default_factory=list, max_length=100)


class AnalyticsLinkRead(BaseModel):
    link_id: int
    title: str
    clicks: int


class AnalyticsRead(BaseModel):
    total_clicks: int
    links: list[AnalyticsLinkRead]


class CreatorRead(BaseModel):
    id: int
    username: str
    display_name: str
    bio: str
    theme: str = "classic"
    social_title: str | None = None
    social_description: str | None = None
    social_image_url: str | None = None
    is_published: bool
    links: list[LinkRead]


def _utc_datetime(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def creator_to_response(creator: Creator, public_only: bool = False) -> CreatorRead:
    now = datetime.now(timezone.utc)
    active_links = sorted(
        (link for link in creator.links if link.is_active and (
            not public_only or (
                (_utc_datetime(link.publish_at) is None or _utc_datetime(link.publish_at) <= now)
                and (_utc_datetime(link.expires_at) is None or _utc_datetime(link.expires_at) > now)
            )
        )),
        key=lambda link: (link.position, link.id),
    )
    return CreatorRead(
        id=creator.id,
        username=creator.username,
        display_name=creator.display_name,
        bio=creator.bio,
        theme=creator.theme or "classic",
        social_title=creator.social_title,
        social_description=creator.social_description,
        social_image_url=creator.social_image_url,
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
    if email_verification_required() and not creator.email_verified:
        raise HTTPException(status_code=403, detail="Please verify your email address before accessing your account")
    return creator


def require_owner(creator: Creator, username: str) -> None:
    if creator.username != username.lower():
        raise HTTPException(status_code=403, detail="You can only manage your own creator page")


@app.post("/api/v1/ai/generate-bio", response_model=BioGenerationResponse, tags=["ai"])
async def generate_creator_bio(
    payload: BioGenerationRequest,
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    """Generate an editable draft; the creator must explicitly save it."""
    try:
        authorize_ai_tool("generate_bio_draft", granted_permissions={"creator:read"})
    except ToolAuthorizationError as exc:
        raise HTTPException(status_code=403, detail="AI tool permission denied") from exc

    audit = AIAuditEvent(
        creator_id=creator.id,
        action_name="generate_bio_draft",
        prompt_version=BIO_PROMPT_VERSION,
        status="started",
        confirmation_required=True,
    )
    db.add(audit)
    db.commit()
    db.refresh(audit)

    api_key = os.getenv("AI_API_KEY", "").strip()
    if not api_key:
        audit.status = "failed"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI bio generation is not configured. Set AI_API_KEY on the backend.",
        )

    base_url = os.getenv("AI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("AI_MODEL", "gpt-4o-mini")
    prompt = build_bio_user_prompt(
        username=creator.username,
        display_name=creator.display_name,
        brief=payload.brief,
        language=payload.language,
        tone=payload.tone,
    )
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": BIO_SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.7,
                    "max_tokens": 180,
                },
            )
            response.raise_for_status()
            result = response.json()
        bio = normalize_bio_output(result["choices"][0]["message"]["content"])
        audit.status = "succeeded"
        db.commit()
        return BioGenerationResponse(
            bio=bio,
            prompt_version=BIO_PROMPT_VERSION,
            requires_confirmation=True,
        )
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError):
        audit.status = "failed"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The AI provider could not generate a bio. Please try again.",
        )


@app.get("/api/v1/ai/audit", response_model=list[AIAuditRead], tags=["ai"])
def list_ai_audit_events(
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    """Return metadata-only AI audit events for the authenticated creator."""
    return db.scalars(
        select(AIAuditEvent)
        .where(AIAuditEvent.creator_id == creator.id)
        .order_by(AIAuditEvent.created_at.desc(), AIAuditEvent.id.desc())
        .limit(100)
    ).all()


@app.get("/health", tags=["operations"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "linkqaz-api"}

@app.get("/ready", tags=["operations"])
def readiness(db: Annotated[Session, Depends(get_db)]) -> dict[str, str]:
    """Report readiness only when the configured database can answer a query."""
    try:
        db.execute(select(1))
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not ready",
        )
    return {"status": "ready", "service": "linkqaz-api"}


def email_verification_required() -> bool:
    return os.getenv("EMAIL_VERIFICATION_REQUIRED", "false").strip().lower() in {"1", "true", "yes"}


def smtp_is_configured() -> bool:
    return bool(os.getenv("SMTP_HOST", "").strip() and os.getenv("SMTP_FROM", "").strip())


def send_account_email(recipient: str, subject: str, body: str) -> None:
    """Send account-action email through explicitly configured SMTP; never log tokens."""
    host = os.getenv("SMTP_HOST", "").strip()
    sender = os.getenv("SMTP_FROM", "").strip()
    if not host or not sender:
        raise RuntimeError("SMTP_HOST and SMTP_FROM must be configured")
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender
    message["To"] = recipient
    message.set_content(body)
    port = int(os.getenv("SMTP_PORT", "587"))
    username = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "")
    use_tls = os.getenv("SMTP_USE_TLS", "true").strip().lower() in {"1", "true", "yes"}
    if port == 465:
        with smtplib.SMTP_SSL(host, port, timeout=10) as server:
            if username:
                server.login(username, password)
            server.send_message(message)
    else:
        with smtplib.SMTP(host, port, timeout=10) as server:
            if use_tls:
                server.starttls()
            if username:
                server.login(username, password)
            server.send_message(message)


def issue_email_action_token(
    db: Session,
    creator: Creator,
    purpose: str,
) -> None:
    raw_token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    lifetime = timedelta(hours=24) if purpose == "verify_email" else timedelta(minutes=30)
    existing_tokens = db.scalars(
        select(EmailActionToken).where(
            EmailActionToken.creator_id == creator.id,
            EmailActionToken.purpose == purpose,
            EmailActionToken.used_at.is_(None),
        )
    ).all()
    for existing in existing_tokens:
        existing.used_at = now
    token_record = EmailActionToken(
        creator_id=creator.id,
        token_hash=sha256(raw_token.encode("utf-8")).hexdigest(),
        purpose=purpose,
        expires_at=now + lifetime,
    )
    db.add(token_record)
    db.commit()
    base_url = os.getenv("FRONTEND_BASE_URL", "http://localhost:5173").rstrip("/")
    page = "verify-email" if purpose == "verify_email" else "reset-password"
    link = f"{base_url}/{page}?token={raw_token}"
    subject = "Verify your LinkQaz email" if purpose == "verify_email" else "Reset your LinkQaz password"
    action = "verify your email address" if purpose == "verify_email" else "set a new password"
    try:
        send_account_email(
            creator.email or "",
            subject,
            f"Use this one-time LinkQaz link to {action}:\n\n{link}\n\n"
            f"This link expires in {'24 hours' if purpose == 'verify_email' else '30 minutes'}. "
            "If you did not request this, you can ignore this message.",
        )
    except Exception:
        db.delete(token_record)
        db.commit()
        raise


def find_valid_email_action_token(db: Session, raw_token: str, purpose: str) -> EmailActionToken | None:
    token_hash = sha256(raw_token.encode("utf-8")).hexdigest()
    record = db.scalar(
        select(EmailActionToken).where(
            EmailActionToken.token_hash == token_hash,
            EmailActionToken.purpose == purpose,
            EmailActionToken.used_at.is_(None),
        )
    )
    if not record:
        return None
    expires_at = _utc_datetime(record.expires_at)
    if expires_at is None or expires_at <= datetime.now(timezone.utc):
        return None
    return record


@app.post("/api/v1/auth/register", response_model=TokenResponse, status_code=201)
def register(payload: RegisterRequest, db: Annotated[Session, Depends(get_db)]):
    username = payload.username.lower()
    required = email_verification_required()
    if required and not smtp_is_configured():
        raise HTTPException(status_code=503, detail="Email verification is enabled but SMTP is not configured")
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
        email_verified=not required,
        password_hash=password_hash.hash(payload.password),
        display_name=payload.display_name,
    )
    db.add(creator)
    db.commit()
    db.refresh(creator)
    if required:
        try:
            issue_email_action_token(db, creator, "verify_email")
        except Exception:
            db.delete(creator)
            db.commit()
            raise HTTPException(status_code=503, detail="Could not send verification email. Please try again later")
        return TokenResponse(
            verification_required=True,
            message="Check your inbox for a verification link before signing in.",
        )
    return TokenResponse(access_token=create_access_token(creator.id))


@app.post("/api/v1/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Annotated[Session, Depends(get_db)]):
    email = payload.email.strip().lower()
    creator = db.scalar(select(Creator).where(Creator.email == email))
    if not creator or not creator.password_hash or not password_hash.verify(
        payload.password, creator.password_hash
    ):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    if email_verification_required() and not creator.email_verified:
        raise HTTPException(status_code=403, detail="Please verify your email address before signing in")
    return TokenResponse(access_token=create_access_token(creator.id))


@app.post("/api/v1/auth/verify-email/request", tags=["authentication"])
def request_email_verification(payload: EmailActionRequest, db: Annotated[Session, Depends(get_db)]):
    creator = db.scalar(select(Creator).where(Creator.email == payload.email))
    if creator and not creator.email_verified and smtp_is_configured():
        try:
            issue_email_action_token(db, creator, "verify_email")
        except Exception:
            pass
    return {"message": "If this account needs verification, an email will be sent shortly."}


@app.post("/api/v1/auth/verify-email/confirm", tags=["authentication"])
def confirm_email_verification(payload: ActionTokenRequest, db: Annotated[Session, Depends(get_db)]):
    record = find_valid_email_action_token(db, payload.token, "verify_email")
    if not record:
        raise HTTPException(status_code=400, detail="Verification link is invalid or expired")
    creator = db.get(Creator, record.creator_id)
    if not creator:
        raise HTTPException(status_code=400, detail="Verification link is invalid or expired")
    creator.email_verified = True
    record.used_at = datetime.now(timezone.utc)
    db.commit()
    return {"message": "Email address verified. You can now sign in."}


@app.post("/api/v1/auth/password-reset/request", tags=["authentication"])
def request_password_reset(payload: EmailActionRequest, db: Annotated[Session, Depends(get_db)]):
    creator = db.scalar(select(Creator).where(Creator.email == payload.email))
    if creator and smtp_is_configured():
        try:
            issue_email_action_token(db, creator, "password_reset")
        except Exception:
            pass
    return {"message": "If an account exists for this email, a password reset link will be sent shortly."}


@app.post("/api/v1/auth/password-reset/confirm", tags=["authentication"])
def confirm_password_reset(payload: PasswordResetConfirmRequest, db: Annotated[Session, Depends(get_db)]):
    record = find_valid_email_action_token(db, payload.token, "password_reset")
    if not record:
        raise HTTPException(status_code=400, detail="Password reset link is invalid or expired")
    creator = db.get(Creator, record.creator_id)
    if not creator:
        raise HTTPException(status_code=400, detail="Password reset link is invalid or expired")
    creator.password_hash = password_hash.hash(payload.new_password)
    now = datetime.now(timezone.utc)
    tokens = db.scalars(
        select(EmailActionToken).where(
            EmailActionToken.creator_id == creator.id,
            EmailActionToken.purpose == "password_reset",
            EmailActionToken.used_at.is_(None),
        )
    ).all()
    for token_record in tokens:
        token_record.used_at = now
    db.commit()
    return {"message": "Password updated. You can now sign in with your new password."}


@app.get("/api/v1/account/export", tags=["privacy"])
def export_creator_account(
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    """Download only the authenticated creator's profile, links, and submitted leads."""
    owned_links = db.scalars(
        select(CreatorLink).where(CreatorLink.creator_id == creator.id).order_by(
            CreatorLink.position, CreatorLink.id
        )
    ).all()
    owned_leads = db.scalars(
        select(CreatorLead).where(CreatorLead.creator_id == creator.id).order_by(
            CreatorLead.created_at, CreatorLead.id
        )
    ).all()
    owned_link_ids = [link.id for link in owned_links]
    owned_clicks = (
        db.scalars(
            select(LinkClick)
            .where(LinkClick.link_id.in_(owned_link_ids))
            .order_by(LinkClick.clicked_at, LinkClick.id)
        ).all()
        if owned_link_ids
        else []
    )
    clicks_by_link: dict[int, list[str]] = {}
    for click in owned_clicks:
        clicks_by_link.setdefault(click.link_id, []).append(
            click.clicked_at.isoformat() if click.clicked_at else None
        )
    owned_ai_events = db.scalars(
        select(AIAuditEvent).where(AIAuditEvent.creator_id == creator.id).order_by(
            AIAuditEvent.created_at, AIAuditEvent.id
        )
    ).all()
    payload = {
        "export_version": 1,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "profile": {
            "username": creator.username,
            "email": creator.email,
            "email_verified": creator.email_verified,
            "display_name": creator.display_name,
            "bio": creator.bio,
            "theme": creator.theme,
            "telegram_chat_id": creator.telegram_chat_id,
            "social_title": creator.social_title,
            "social_description": creator.social_description,
            "social_image_url": creator.social_image_url,
            "is_published": creator.is_published,
        },
        "links": [
            {
                "title": link.title,
                "url": link.url,
                "category": link.category,
                "publish_at": link.publish_at.isoformat() if link.publish_at else None,
                "expires_at": link.expires_at.isoformat() if link.expires_at else None,
                "position": link.position,
                "is_active": link.is_active,
                "click_timestamps": clicks_by_link.get(link.id, []),
            }
            for link in owned_links
        ],
        "link_clicks_total": len(owned_clicks),
        "ai_activity": [
            {
                "action_name": event.action_name,
                "prompt_version": event.prompt_version,
                "status": event.status,
                "confirmation_required": event.confirmation_required,
                "created_at": event.created_at.isoformat() if event.created_at else None,
            }
            for event in owned_ai_events
        ],
        "leads": [
            {
                "name": lead.name,
                "email": lead.email,
                "message": lead.message,
                "status": lead.status,
                "internal_notes": lead.internal_notes,
                "created_at": lead.created_at.isoformat() if lead.created_at else None,
            }
            for lead in owned_leads
        ],
    }
    return Response(
        content=json.dumps(payload, ensure_ascii=False, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="linkqaz-account-export.json"'},
    )


@app.delete("/api/v1/account", status_code=status.HTTP_204_NO_CONTENT, tags=["privacy"])
def delete_creator_account(
    payload: DeleteAccountRequest,
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    """Permanently delete the account and its associated personal data."""
    if not creator.password_hash or not password_hash.verify(payload.password, creator.password_hash):
        raise HTTPException(status_code=400, detail="Password confirmation failed")

    link_ids = db.scalars(
        select(CreatorLink.id).where(CreatorLink.creator_id == creator.id)
    ).all()
    if link_ids:
        db.query(LinkClick).filter(LinkClick.link_id.in_(link_ids)).delete(synchronize_session=False)
    db.query(CreatorLead).filter(CreatorLead.creator_id == creator.id).delete(synchronize_session=False)
    db.query(AIAuditEvent).filter(AIAuditEvent.creator_id == creator.id).delete(synchronize_session=False)
    db.query(EmailActionToken).filter(EmailActionToken.creator_id == creator.id).delete(synchronize_session=False)
    db.query(CreatorLink).filter(CreatorLink.creator_id == creator.id).delete(synchronize_session=False)
    db.delete(creator)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get("/api/v1/auth/me", response_model=CreatorRead)
def get_me(creator: Annotated[Creator, Depends(get_current_creator)],
           db: Annotated[Session, Depends(get_db)]):
    creator = db.scalar(
        select(Creator).options(selectinload(Creator.links)).where(Creator.id == creator.id)
    )
    return creator_to_response(creator)


@app.get("/u/{username}", response_class=HTMLResponse, include_in_schema=False)
def public_creator_preview_html(
    username: str,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
):
    """Serve crawler-readable Open Graph metadata while browsers load the React app."""
    creator = db.scalar(
        select(Creator).where(
            Creator.username == username.lower(),
            Creator.is_published.is_(True),
        )
    )
    if not creator:
        return HTMLResponse(
            "<!doctype html><html lang='en'><head><title>Page unavailable | LinkQaz</title></head><body><h1>Page unavailable</h1></body></html>",
            status_code=404,
        )
    base_url = os.getenv("PUBLIC_BASE_URL", "").strip().rstrip("/") or str(request.base_url).rstrip("/")
    canonical_url = f"{base_url}/u/{creator.username}"
    title = creator.social_title or f"{creator.display_name} | LinkQaz"
    description = creator.social_description or creator.bio or f"Visit {creator.display_name}'s creator page on LinkQaz."
    image_meta = (
        f'<meta property="og:image" content="{html.escape(creator.social_image_url, quote=True)}">'
        f'<meta name="twitter:image" content="{html.escape(creator.social_image_url, quote=True)}">'
        if creator.social_image_url else ""
    )
    safe_title = html.escape(title, quote=True)
    safe_description = html.escape(description, quote=True)
    safe_url = html.escape(canonical_url, quote=True)
    return HTMLResponse(f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{safe_title}</title>
<meta name="description" content="{safe_description}">
<link rel="canonical" href="{safe_url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="LinkQaz">
<meta property="og:title" content="{safe_title}">
<meta property="og:description" content="{safe_description}">
<meta property="og:url" content="{safe_url}">
<meta name="twitter:card" content="{"summary_large_image" if creator.social_image_url else "summary"}">
<meta name="twitter:title" content="{safe_title}">
<meta name="twitter:description" content="{safe_description}">
{image_meta}
<link rel="stylesheet" href="/assets/index.css">
</head>
<body>
<div id="root"></div>
<script type="module" src="/assets/index.js"></script>
</body>
</html>""")


@app.get("/api/v1/creators/{username}", response_model=CreatorRead)
def get_creator(username: str, db: Annotated[Session, Depends(get_db)]):
    creator = db.scalar(
        select(Creator).options(selectinload(Creator.links)).where(
            Creator.username == username.lower(), Creator.is_published.is_(True)
        )
    )
    if not creator:
        raise HTTPException(status_code=404, detail="Published creator not found")
    return creator_to_response(creator, public_only=True)




@app.get("/api/v1/creators/{username}/telegram", response_model=CreatorTelegramSettingsRead, tags=["integrations"])
def get_creator_telegram_settings(
    username: str,
    creator: Annotated[Creator, Depends(get_current_creator)],
):
    require_owner(creator, username)
    return CreatorTelegramSettingsRead(chat_id=creator.telegram_chat_id)


@app.patch("/api/v1/creators/{username}/telegram", response_model=CreatorTelegramSettingsRead, tags=["integrations"])
def update_creator_telegram_settings(
    username: str,
    payload: CreatorTelegramSettingsUpdate,
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    require_owner(creator, username)
    creator.telegram_chat_id = payload.chat_id
    db.commit()
    db.refresh(creator)
    return CreatorTelegramSettingsRead(chat_id=creator.telegram_chat_id)


async def notify_telegram_lead(creator: Creator, lead: CreatorLead) -> None:
    """Send a best-effort Telegram notification; lead storage never depends on Telegram."""
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = (creator.telegram_chat_id or os.getenv("TELEGRAM_CHAT_ID", "")).strip()
    if not bot_token or not chat_id:
        return
    message_text = (
        f"New LinkQaz lead for @{creator.username}\n"
        f"Name: {lead.name}\nEmail: {lead.email}\n"
        f"Message: {lead.message}"
    )
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.post(
                f"https://api.telegram.org/bot{bot_token}/sendMessage",
                json={"chat_id": chat_id, "text": message_text},
            )
            response.raise_for_status()
    except httpx.HTTPError:
        return


@app.post("/api/v1/creators/{username}/leads", response_model=LeadCreatedResponse, status_code=201, tags=["leads"])
async def create_creator_lead(
    username: str,
    payload: LeadCreate,
    db: Annotated[Session, Depends(get_db)],
):
    creator = db.scalar(
        select(Creator).where(Creator.username == username.lower(), Creator.is_published.is_(True))
    )
    if not creator:
        raise HTTPException(status_code=404, detail="Published creator not found")
    if payload.website.strip():
        return LeadCreatedResponse(id=0, status="received")
    lead = CreatorLead(
        creator_id=creator.id,
        name=payload.name,
        email=payload.email,
        message=payload.message,
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)
    await notify_telegram_lead(creator, lead)
    return LeadCreatedResponse(id=lead.id, status=lead.status)


@app.get("/api/v1/leads", response_model=list[LeadRead], tags=["leads"])
def list_creator_leads(
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    return db.scalars(
        select(CreatorLead)
        .where(CreatorLead.creator_id == creator.id)
        .order_by(CreatorLead.created_at.desc(), CreatorLead.id.desc())
        .limit(200)
    ).all()


@app.patch("/api/v1/leads/{lead_id}", response_model=LeadRead, tags=["leads"])
def update_creator_lead(
    lead_id: int,
    payload: LeadUpdate,
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    lead = db.get(CreatorLead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    if lead.creator_id != creator.id:
        raise HTTPException(status_code=403, detail="You cannot manage another creator's leads")
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="Provide a status or internal note to update")
    for field, value in changes.items():
        setattr(lead, field, value)
    db.commit()
    db.refresh(lead)
    return lead


@app.get("/r/{link_id}", tags=["analytics"])
def track_link_click(link_id: int, db: Annotated[Session, Depends(get_db)]):
    link = db.get(CreatorLink, link_id)
    now = datetime.now(timezone.utc)
    if (
        not link or not link.is_active
        or (_utc_datetime(link.publish_at) is not None and _utc_datetime(link.publish_at) > now)
        or (_utc_datetime(link.expires_at) is not None and _utc_datetime(link.expires_at) <= now)
    ):
        raise HTTPException(status_code=404, detail="Link not found")
    db.add(LinkClick(link_id=link.id))
    db.commit()
    return RedirectResponse(url=link.url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)


def analytics_rows(
    creator: Creator,
    db: Session,
    start_date: date | None,
    end_date: date | None,
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(status_code=422, detail="start_date must be on or before end_date")

    join_condition = CreatorLink.id == LinkClick.link_id
    if start_date:
        start_at = datetime.combine(start_date, time.min, tzinfo=timezone.utc)
        join_condition = and_(join_condition, LinkClick.clicked_at >= start_at)
    if end_date:
        end_exclusive = datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=timezone.utc)
        join_condition = and_(join_condition, LinkClick.clicked_at < end_exclusive)

    rows = db.execute(
        select(
            CreatorLink.id,
            CreatorLink.title,
            func.count(LinkClick.id).label("clicks"),
        )
        .outerjoin(LinkClick, join_condition)
        .where(CreatorLink.creator_id == creator.id)
        .group_by(CreatorLink.id, CreatorLink.title, CreatorLink.position)
        .order_by(CreatorLink.position, CreatorLink.id)
    ).all()
    return [
        AnalyticsLinkRead(link_id=row.id, title=row.title, clicks=row.clicks)
        for row in rows
    ]


@app.get("/api/v1/analytics", response_model=AnalyticsRead, tags=["analytics"])
def get_creator_analytics(
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
):
    links = analytics_rows(creator, db, start_date, end_date)
    return AnalyticsRead(total_clicks=sum(item.clicks for item in links), links=links)


@app.get("/api/v1/analytics/export", tags=["analytics"])
def export_creator_analytics(
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
):
    links = analytics_rows(creator, db, start_date, end_date)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["link_id", "link_title", "clicks", "start_date", "end_date"])
    for item in links:
        writer.writerow([
            item.link_id,
            item.title,
            item.clicks,
            start_date.isoformat() if start_date else "",
            end_date.isoformat() if end_date else "",
        ])
    return Response(
        content=output.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="linkqaz-analytics.csv"'},
    )


@app.patch("/api/v1/creators/{username}", response_model=CreatorRead)
def update_creator_profile(
    username: str,
    payload: CreatorProfileUpdate,
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    require_owner(creator, username)
    changes = {
        field: value
        for field, value in payload.model_dump(exclude_unset=True).items()
        if value is not None
    }
    if "display_name" in changes and not changes["display_name"]:
        raise HTTPException(status_code=422, detail="Display name cannot be blank")
    for field, value in changes.items():
        setattr(creator, field, value)
    db.commit()
    refreshed = db.scalar(
        select(Creator).options(selectinload(Creator.links)).where(Creator.id == creator.id)
    )
    return creator_to_response(refreshed)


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


@app.patch("/api/v1/creators/{username}/links/reorder", response_model=CreatorRead)
def reorder_creator_links(
    username: str,
    payload: LinkOrderUpdate,
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    require_owner(creator, username)
    links = db.scalars(
        select(CreatorLink)
        .where(CreatorLink.creator_id == creator.id, CreatorLink.is_active.is_(True))
        .order_by(CreatorLink.position, CreatorLink.id)
    ).all()
    current_ids = [link.id for link in links]
    if len(payload.link_ids) != len(set(payload.link_ids)) or set(payload.link_ids) != set(current_ids):
        raise HTTPException(
            status_code=422,
            detail="link_ids must contain every active link exactly once",
        )
    links_by_id = {link.id: link for link in links}
    for position, link_id in enumerate(payload.link_ids):
        links_by_id[link_id].position = position
    db.commit()
    refreshed = db.scalar(
        select(Creator).options(selectinload(Creator.links)).where(Creator.id == creator.id)
    )
    return creator_to_response(refreshed)


@app.patch("/api/v1/creators/{username}/categories/rename", tags=["links"])
def rename_creator_link_category(
    username: str,
    payload: LinkCategoryRename,
    creator: Annotated[Creator, Depends(get_current_creator)],
    db: Annotated[Session, Depends(get_db)],
):
    require_owner(creator, username)
    if payload.old_category == payload.new_category:
        return {"updated_links": 0, "category": payload.new_category}
    result = db.execute(
        update(CreatorLink)
        .where(
            CreatorLink.creator_id == creator.id,
            CreatorLink.category == payload.old_category,
        )
        .values(category=payload.new_category)
    )
    db.commit()
    return {"updated_links": result.rowcount or 0, "category": payload.new_category}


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
        category=payload.category,
        publish_at=payload.publish_at,
        expires_at=payload.expires_at,
        position=payload.position,
    )
    db.add(link)
    db.commit()
    db.refresh(link)
    return link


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
    link.category = payload.category
    link.publish_at = payload.publish_at
    link.expires_at = payload.expires_at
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

from contextlib import asynccontextmanager
from typing import Annotated
from urllib.parse import urlparse

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .database import Base, Creator, CreatorLink, engine, get_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="LinkQaz API",
    description="API for creator profiles and public links.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["*"],
)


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


class LinkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    url: str
    position: int
    is_active: bool


class CreatorCreate(BaseModel):
    username: str = Field(pattern=r"^[a-zA-Z0-9_]{3,40}$")
    display_name: str = Field(min_length=1, max_length=100)
    bio: str = Field(default="", max_length=500)


class CreatorRead(BaseModel):
    id: int
    username: str
    display_name: str
    bio: str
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
        links=[LinkRead.model_validate(link) for link in active_links],
    )


@app.get("/health", tags=["operations"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "linkqaz-api"}


@app.post("/api/v1/creators", response_model=CreatorRead, status_code=status.HTTP_201_CREATED)
def create_creator(payload: CreatorCreate, db: Annotated[Session, Depends(get_db)]):
    existing = db.scalar(select(Creator).where(Creator.username == payload.username.lower()))
    if existing:
        raise HTTPException(status_code=409, detail="Username is already taken")

    creator = Creator(
        username=payload.username.lower(),
        display_name=payload.display_name,
        bio=payload.bio,
    )
    db.add(creator)
    db.commit()
    db.refresh(creator)
    return creator_to_response(creator)


@app.get("/api/v1/creators/{username}", response_model=CreatorRead)
def get_creator(username: str, db: Annotated[Session, Depends(get_db)]):
    creator = db.scalar(
        select(Creator)
        .options(selectinload(Creator.links))
        .where(Creator.username == username.lower(), Creator.is_published.is_(True))
    )
    if not creator:
        raise HTTPException(status_code=404, detail="Published creator not found")
    return creator_to_response(creator)


@app.patch("/api/v1/creators/{username}/publish", response_model=CreatorRead)
def publish_creator(username: str, db: Annotated[Session, Depends(get_db)]):
    """Development-only publish action; authentication must be added before production."""
    creator = db.scalar(
        select(Creator)
        .options(selectinload(Creator.links))
        .where(Creator.username == username.lower())
    )
    if not creator:
        raise HTTPException(status_code=404, detail="Creator not found")
    creator.is_published = True
    db.commit()
    db.refresh(creator)
    return creator_to_response(creator)


@app.post(
    "/api/v1/creators/{username}/links",
    response_model=LinkRead,
    status_code=status.HTTP_201_CREATED,
)
def add_link(
    username: str,
    payload: LinkCreate,
    db: Annotated[Session, Depends(get_db)],
):
    creator = db.scalar(select(Creator).where(Creator.username == username.lower()))
    if not creator:
        raise HTTPException(status_code=404, detail="Creator not found")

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


@app.patch("/api/v1/links/{link_id}", response_model=LinkRead)
def update_link(
    link_id: int,
    payload: LinkCreate,
    db: Annotated[Session, Depends(get_db)],
):
    link = db.get(CreatorLink, link_id)
    if not link:
        raise HTTPException(status_code=404, detail="Link not found")
    link.title = payload.title
    link.url = payload.url
    link.position = payload.position
    db.commit()
    db.refresh(link)
    return link


@app.delete("/api/v1/links/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_link(link_id: int, db: Annotated[Session, Depends(get_db)]):
    link = db.get(CreatorLink, link_id)
    if not link:
        raise HTTPException(status_code=404, detail="Link not found")
    db.delete(link)
    db.commit()

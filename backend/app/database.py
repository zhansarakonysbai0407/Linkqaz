import os
from collections.abc import Generator
from datetime import datetime, timezone

from sqlalchemy import Boolean, ForeignKey, Integer, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./linkqaz.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


class Creator(Base):
    __tablename__ = "creators"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    email: Mapped[str | None] = mapped_column(String(255), unique=True, index=True, nullable=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    display_name: Mapped[str] = mapped_column(String(100))
    bio: Mapped[str] = mapped_column(String(500), default="")
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)
    links: Mapped[list["CreatorLink"]] = relationship(
        back_populates="creator", cascade="all, delete-orphan"
    )
    leads: Mapped[list["CreatorLead"]] = relationship(
        back_populates="creator", cascade="all, delete-orphan"
    )
    telegram_settings: Mapped["CreatorTelegramSettings | None"] = relationship(
        back_populates="creator", cascade="all, delete-orphan", uselist=False
    )


class CreatorLink(Base):
    __tablename__ = "creator_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    creator_id: Mapped[int] = mapped_column(ForeignKey("creators.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(80))
    url: Mapped[str] = mapped_column(String(2048))
    position: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    click_count: Mapped[int] = mapped_column(Integer, default=0)
    creator: Mapped[Creator] = relationship(back_populates="links")


def get_db() -> Generator:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class CreatorLead(Base):
    __tablename__ = "creator_leads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    creator_id: Mapped[int] = mapped_column(ForeignKey("creators.id", ondelete="CASCADE"), index=True)
    visitor_name: Mapped[str] = mapped_column(String(100))
    visitor_email: Mapped[str] = mapped_column(String(255))
    message: Mapped[str] = mapped_column(String(2000))
    created_at: Mapped[str] = mapped_column(String(40), default=lambda: datetime.now(timezone.utc).isoformat())
    creator: Mapped[Creator] = relationship(back_populates="leads")


class CreatorTelegramSettings(Base):
    __tablename__ = "creator_telegram_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    creator_id: Mapped[int] = mapped_column(ForeignKey("creators.id", ondelete="CASCADE"), unique=True, index=True)
    chat_id: Mapped[str] = mapped_column(String(64))
    creator: Mapped[Creator] = relationship(back_populates="telegram_settings")

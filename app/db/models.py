from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class ReviewRun(Base):
    __tablename__ = "review_runs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    org_id: Mapped[str] = mapped_column(String(128), default="default", index=True)
    repo_url: Mapped[str] = mapped_column(String(512))
    pr_number: Mapped[int] = mapped_column(Integer)
    diff: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), default="pending", index=True)
    idempotency_key: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    findings: Mapped[list[dict] | None] = mapped_column(JSON, nullable=True, default=None)
    trace_steps: Mapped[list[str] | None] = mapped_column(JSON, nullable=True, default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )


class OrgQuota(Base):
    __tablename__ = "org_quotas"

    org_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    max_reviews: Mapped[int] = mapped_column(Integer, default=5)
    used_reviews: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

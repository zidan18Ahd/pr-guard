from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from typing import List
from typing import Optional
from datetime import datetime, timezone
class Base(DeclarativeBase):
    pass
class ReviewRun(Base):
    __tablename__ = "review_runs"
    id: Mapped[int] = mapped_column(primary_key=True,autoincrement=True)
    repo_url:Mapped[str]
    pr_number:Mapped[int]
    diff: Mapped[str]
    status:Mapped[str] = mapped_column(default="pending")
    idempotency_key:Mapped[str] = mapped_column(unique=True, index=True)
    created_at:Mapped[datetime]= mapped_column(default=lambda: datetime.now(timezone.utc))



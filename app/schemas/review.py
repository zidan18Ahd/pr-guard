from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ReviewCreate(BaseModel):
    org_id: str = "default"
    repo_url: str
    pr_number: int
    diff: str
    idempotency_key: str

    model_config = ConfigDict(extra="forbid")


class ReviewResponse(BaseModel):
    id: int
    org_id: str
    status: str
    created_at: datetime
    repo_url: str
    pr_number: int
    idempotency_key: str
    findings: list[dict] | None = None
    trace_steps: list[str] | None = None

    model_config = ConfigDict(from_attributes=True)


class QuotaSet(BaseModel):
    max_reviews: int
    reset_used: bool = False

    model_config = ConfigDict(extra="forbid")


class QuotaResponse(BaseModel):
    org_id: str
    max_reviews: int
    used_reviews: int

    model_config = ConfigDict(from_attributes=True)

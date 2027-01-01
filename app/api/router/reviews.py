from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import models
from app.db.session import get_db
from app.queue.rabbitmq import publish
from app.schemas.review import ReviewCreate, ReviewResponse

router = APIRouter(prefix="/api/v1/reviews", tags=["reviews"])


def _consume_org_quota(db: Session, org_id: str) -> None:
    """Atomically increment org quota inside the active DB transaction.

    If an org quota row exists and used_reviews >= max_reviews, Postgres returns
    no row and we reject with 429 — zero race conditions even under concurrent bursts.
    """
    exists = db.execute(
        text("SELECT 1 FROM org_quotas WHERE org_id = :org_id"),
        {"org_id": org_id},
    ).scalar()
    if not exists:
        return

    updated = db.execute(
        text(
            """
            UPDATE org_quotas
            SET used_reviews = used_reviews + 1
            WHERE org_id = :org_id AND used_reviews < max_reviews
            RETURNING used_reviews
            """
        ),
        {"org_id": org_id},
    ).scalar()

    if updated is None:
        raise HTTPException(status_code=429, detail="Organization review quota exceeded")


@router.post("", response_model=ReviewResponse, status_code=202)
def create_review(payload: ReviewCreate, db: Session = Depends(get_db)):
    try:
        review = models.ReviewRun(
            org_id=payload.org_id,
            repo_url=payload.repo_url,
            pr_number=payload.pr_number,
            diff=payload.diff,
            idempotency_key=payload.idempotency_key,
        )
        db.add(review)
        # Flush first so duplicate idempotency_key raises IntegrityError BEFORE charging quota.
        db.flush()
        _consume_org_quota(db, payload.org_id)
        db.commit()
        db.refresh(review)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Duplicate webhook")
    except HTTPException:
        db.rollback()
        raise

    publish(review.id)
    return review


@router.get("", response_model=list[ReviewResponse])
def list_reviews(
    org_id: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    stmt = select(models.ReviewRun).order_by(models.ReviewRun.id.desc()).limit(limit)
    if org_id:
        stmt = stmt.where(models.ReviewRun.org_id == org_id)
    return list(db.scalars(stmt).all())


@router.get("/{review_id}", response_model=ReviewResponse)
def get_review(review_id: int, db: Session = Depends(get_db)):
    review = db.get(models.ReviewRun, review_id)
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    return review

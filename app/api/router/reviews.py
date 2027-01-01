from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import models
from app.db.session import get_db
from app.queue.rabbitmq import publish
from app.schemas.review import ReviewCreate, ReviewResponse

router = APIRouter(prefix="/api/v1/reviews", tags=["reviews"])


@router.post("", response_model=ReviewResponse, status_code=202)
def create_review(payload: ReviewCreate, db: Session = Depends(get_db)):
    try:
        review = models.ReviewRun(
            repo_url=payload.repo_url,
            pr_number=payload.pr_number,
            diff=payload.diff,
            idempotency_key=payload.idempotency_key,
        )
        db.add(review)
        db.commit()
        db.refresh(review)
        publish(review.id)
        return review
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Duplicate webhook")


@router.get("/{review_id}", response_model=ReviewResponse)
def get_review(review_id: int, db: Session = Depends(get_db)):
    review = db.get(models.ReviewRun, review_id)
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    return review
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.models import OrgQuota
from app.db.session import get_db
from app.schemas.review import QuotaResponse, QuotaSet

router = APIRouter(prefix="/api/v1/quotas", tags=["quotas"])


@router.put("/{org_id}", response_model=QuotaResponse)
def set_quota(org_id: str, payload: QuotaSet, db: Session = Depends(get_db)):
    if payload.max_reviews < 0:
        raise HTTPException(status_code=400, detail="max_reviews must be >= 0")

    quota = db.get(OrgQuota, org_id)
    if not quota:
        quota = OrgQuota(org_id=org_id, max_reviews=payload.max_reviews, used_reviews=0)
        db.add(quota)
    else:
        quota.max_reviews = payload.max_reviews
        if payload.reset_used:
            quota.used_reviews = 0

    db.commit()
    db.refresh(quota)
    return quota


@router.get("/{org_id}", response_model=QuotaResponse)
def get_quota(org_id: str, db: Session = Depends(get_db)):
    quota = db.get(OrgQuota, org_id)
    if not quota:
        raise HTTPException(status_code=404, detail="Org quota not found")
    return quota

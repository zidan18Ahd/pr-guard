from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.router.quotas import router as quotas_router
from app.api.router.reviews import router as reviews_router
from app.db.session import get_db

app = FastAPI(title="PR Guard — AI Code Review Backend", version="0.5.0")

app.include_router(reviews_router)
app.include_router(quotas_router)


@app.get("/health", tags=["health"])
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1")).scalar()
        return {"status": "ok", "db": "connected"}
    except Exception:
        raise HTTPException(status_code=503, detail="Database unavailable")

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from app.db.session import get_db
app=FastAPI()
from app.api.router.reviews import router as reviews_router
app.include_router(reviews_router)
@app.get("/db")
def db_test(db=Depends(get_db)):
    test=db.execute(text("SELECT 1")).scalar()
    try:
        return {"message": "Database test successful", "result": test}
        
    except HTTPException:
        raise {"message": "Database test failed", "result": None}
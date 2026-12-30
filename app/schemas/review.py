from pydantic import BaseModel,ConfigDict
from datetime import datetime

class ReviewCreate(BaseModel):
    repo_url: str
    pr_number: int
    diff: str
    idempotency_key: str

    model_config = ConfigDict(extra="forbid")
class ReviewResponse(BaseModel):
    id:int
    status:str
    created_at:datetime
    repo_url:str
    pr_number:int
    idempotency_key:str
    model_config = ConfigDict(extra="forbid")
    



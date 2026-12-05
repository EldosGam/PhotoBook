from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class ReviewRead(BaseModel):
    id: int
    user_id: Optional[int] = None
    author_name: str
    category_name: Optional[str] = None
    rating: int
    comment: str
    photo_url: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

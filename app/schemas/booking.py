from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


class BookingCreate(BaseModel):
    category_id: int = Field(gt=0)

    full_name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=5, max_length=30)

    city: str = Field(min_length=2, max_length=100)
    address: str = Field(min_length=3, max_length=255)

    booking_date: datetime
    comment: Optional[str] = None


class BookingRead(BaseModel):
    id: int
    user_id: int
    category_id: int
    category_name: Optional[str] = None

    full_name: str
    phone: str

    city: str
    address: str

    booking_date: datetime
    comment: Optional[str] = None

    booking_type: str
    status: str

    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

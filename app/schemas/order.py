from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class OrderCreate(BaseModel):
    session_datetime: datetime
    city: str = Field(default="Кокшетау", min_length=2, max_length=100)
    address: str = Field(default="По согласованию", min_length=2, max_length=255)
    comment: Optional[str] = Field(default=None, max_length=500)


class OrderItemRead(BaseModel):
    id: int
    order_id: int
    service_id: int
    quantity: int
    price: float

    model_config = ConfigDict(from_attributes=True)


class OrderRead(BaseModel):
    id: int
    user_id: int
    total_price: float
    status: str
    session_datetime: datetime
    created_at: datetime
    items: list[OrderItemRead] = []

    model_config = ConfigDict(from_attributes=True)

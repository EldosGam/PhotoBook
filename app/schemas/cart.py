from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class CartItemCreate(BaseModel):
    service_id: int = Field(gt=0)
    quantity: int = Field(default=1, ge=1)
    comment: Optional[str] = Field(default="", max_length=400)


class CartItemUpdate(BaseModel):
    quantity: Optional[int] = Field(default=None, ge=1)
    comment: Optional[str] = Field(default=None, max_length=400)


class ServiceShortRead(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    price: float
    duration: int
    image: Optional[str] = None
    category_id: int

    model_config = ConfigDict(from_attributes=True)


class CartItemRead(BaseModel):
    id: int
    cart_id: int
    service_id: int
    quantity: int
    comment: Optional[str] = ""
    service: Optional[ServiceShortRead] = None

    model_config = ConfigDict(from_attributes=True)


class CartRead(BaseModel):
    id: int
    user_id: int
    items: list[CartItemRead] = []
    total_price: float = 0.0
    total_hours: int = 0
    items_count: int = 0

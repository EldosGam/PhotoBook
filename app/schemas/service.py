from pydantic import BaseModel, Field, ConfigDict


class ServiceCreate(BaseModel):
    title: str = Field(min_length=2, max_length=150)
    description: str | None = None
    price: float = Field(default=0.0, ge=0)
    duration: int = Field(default=1, ge=1, le=48)
    image: str | None = None
    category_id: int = Field(gt=0)


class ServiceRead(BaseModel):
    id: int
    title: str
    description: str | None = None
    price: float = 0.0
    duration: int = 1
    image: str | None = None
    category_id: int

    model_config = ConfigDict(from_attributes=True)

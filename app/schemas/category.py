from pydantic import BaseModel, Field, ConfigDict


class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str | None = None
    image: str | None = None


class CategoryRead(BaseModel):
    id: int
    name: str
    description: str | None = None
    image: str | None = None

    model_config = ConfigDict(from_attributes=True)

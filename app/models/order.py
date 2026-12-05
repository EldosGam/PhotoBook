from sqlalchemy import Column, Integer, Float, String, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.database import Base


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    total_price = Column(Float, nullable=False)
    status = Column(String(30), default="pending")

    session_datetime = Column(DateTime, nullable=False)

    created_at = Column(
        DateTime,
        server_default=func.now()
    )

from sqlalchemy import Column, Integer, String, ForeignKey
from app.database import Base


class CartItem(Base):
    __tablename__ = "cart_items"

    id = Column(Integer, primary_key=True, index=True)

    cart_id = Column(
        Integer,
        ForeignKey("cart.id"),
        nullable=False
    )

    service_id = Column(
        Integer,
        ForeignKey("services.id"),
        nullable=False
    )

    quantity = Column(Integer, default=1, nullable=False)
    comment = Column(String(400), nullable=True, default="")

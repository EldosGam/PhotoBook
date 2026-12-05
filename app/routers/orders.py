from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.booking import Booking
from app.models.cart import Cart
from app.models.cart_item import CartItem
from app.models.service import Service
from app.models.user import User
from app.schemas.order import OrderCreate, OrderRead
from app.routers.auth import get_current_user

router = APIRouter(prefix="/orders", tags=["Заказы из корзины"])


@router.post("/", response_model=OrderRead)
def create_order(
    order_data: OrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if order_data.session_datetime <= datetime.now():
        raise HTTPException(
            status_code=400,
            detail="Дата фотосессии должна быть в будущем"
        )

    cart = db.query(Cart).filter(Cart.user_id == current_user.id).first()
    if cart is None:
        raise HTTPException(status_code=400, detail="Корзина пуста")

    cart_items = db.query(CartItem).filter(CartItem.cart_id == cart.id).all()
    if not cart_items:
        raise HTTPException(status_code=400, detail="Корзина пуста")

    total_price = 0.0
    order_items_data = []
    first_category_id = None
    item_notes = []

    for item in cart_items:
        service = db.query(Service).filter(Service.id == item.service_id).first()
        if service is None:
            raise HTTPException(status_code=400, detail="Одна из услуг больше недоступна")
        if first_category_id is None:
            first_category_id = service.category_id
        total_price += service.price * item.quantity
        order_items_data.append({
            "service_id": service.id,
            "title": service.title,
            "quantity": item.quantity,
            "price": service.price,
            "comment": (item.comment or "").strip()
        })
        if item.comment and item.comment.strip():
            item_notes.append(f"{service.title}: {item.comment.strip()}")

    order = Order(
        user_id=current_user.id,
        total_price=total_price,
        status="pending",
        session_datetime=order_data.session_datetime
    )
    db.add(order)
    db.flush()

    for item in order_items_data:
        db.add(OrderItem(
            order_id=order.id,
            service_id=item["service_id"],
            quantity=item["quantity"],
            price=item["price"]
        ))

    if first_category_id is not None:
        summary_services = ", ".join(f"{i['title']} (x{i['quantity']})" for i in order_items_data)
        full_comment = f"Заказ #{order.id} ({total_price:,.0f} ₸): {summary_services}"
        if item_notes:
            full_comment += " | Пожелания к пакетам: " + "; ".join(item_notes)
        if order_data.comment:
            full_comment += f" | Комментарий к заказу: {order_data.comment.strip()}"

        db.add(Booking(
            user_id=current_user.id,
            category_id=first_category_id,
            full_name=current_user.username,
            phone="Уточняется по заказу",
            email=current_user.email,
            city=order_data.city,
            address=order_data.address,
            booking_date=order_data.session_datetime,
            comment=full_comment,
            booking_type="cart_order",
            status="pending"
        ))

    db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).delete(synchronize_session=False)

    db.commit()
    db.refresh(order)

    items = db.query(OrderItem).filter(OrderItem.order_id == order.id).all()
    return {
        "id": order.id,
        "user_id": order.user_id,
        "total_price": order.total_price,
        "status": order.status,
        "session_datetime": order.session_datetime,
        "created_at": order.created_at,
        "items": items
    }


@router.get("/", response_model=list[OrderRead])
def get_orders(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    orders = db.query(Order).filter(
        Order.user_id == current_user.id
    ).order_by(Order.id.desc()).all()

    result = []
    for order in orders:
        items = db.query(OrderItem).filter(OrderItem.order_id == order.id).all()
        result.append({
            "id": order.id,
            "user_id": order.user_id,
            "total_price": order.total_price,
            "status": order.status,
            "session_datetime": order.session_datetime,
            "created_at": order.created_at,
            "items": items
        })
    return result


@router.get("/{order_id}", response_model=OrderRead)
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == current_user.id
    ).first()
    if order is None:
        raise HTTPException(status_code=404, detail="Бронирование не найдено")

    items = db.query(OrderItem).filter(OrderItem.order_id == order.id).all()
    return {
        "id": order.id,
        "user_id": order.user_id,
        "total_price": order.total_price,
        "status": order.status,
        "session_datetime": order.session_datetime,
        "created_at": order.created_at,
        "items": items
    }

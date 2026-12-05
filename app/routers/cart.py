from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.cart import Cart
from app.models.cart_item import CartItem
from app.models.service import Service
from app.models.user import User
from app.schemas.cart import CartItemCreate, CartItemUpdate, CartRead, CartItemRead
from app.routers.auth import get_current_user

router = APIRouter(prefix="/cart", tags=["Корзина"])


def get_or_create_cart(user_id: int, db: Session):
    cart = db.query(Cart).filter(Cart.user_id == user_id).first()
    if cart is None:
        cart = Cart(user_id=user_id)
        db.add(cart)
        db.commit()
        db.refresh(cart)
    return cart


def serialize_cart_items(items: list[CartItem], db: Session):
    result = []
    total_price = 0.0
    total_hours = 0
    items_count = 0
    for item in items:
        service = db.query(Service).filter(Service.id == item.service_id).first()
        if service:
            total_price += service.price * item.quantity
            total_hours += (service.duration or 1) * item.quantity
        items_count += item.quantity
        result.append({
            "id": item.id,
            "cart_id": item.cart_id,
            "service_id": item.service_id,
            "quantity": item.quantity,
            "comment": item.comment or "",
            "service": service
        })
    return result, total_price, total_hours, items_count


@router.get("/", response_model=CartRead)
def get_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    cart = get_or_create_cart(current_user.id, db)
    items = db.query(CartItem).filter(CartItem.cart_id == cart.id).all()
    serialized, total_price, total_hours, items_count = serialize_cart_items(items, db)
    return {
        "id": cart.id,
        "user_id": cart.user_id,
        "items": serialized,
        "total_price": total_price,
        "total_hours": total_hours,
        "items_count": items_count
    }


@router.post("/items", response_model=CartItemRead)
def add_to_cart(
    item_data: CartItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    service = db.query(Service).filter(Service.id == item_data.service_id).first()
    if service is None:
        raise HTTPException(status_code=404, detail="Услуга не найдена")

    cart = get_or_create_cart(current_user.id, db)
    clean_comment = (item_data.comment or "").strip()

    item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.service_id == item_data.service_id
    ).first()

    if item:
        item.quantity += item_data.quantity
        if clean_comment:
            item.comment = f"{item.comment} | {clean_comment}".strip(" |") if item.comment else clean_comment
    else:
        item = CartItem(
            cart_id=cart.id,
            service_id=item_data.service_id,
            quantity=item_data.quantity,
            comment=clean_comment
        )
        db.add(item)

    db.commit()
    db.refresh(item)
    return {
        "id": item.id,
        "cart_id": item.cart_id,
        "service_id": item.service_id,
        "quantity": item.quantity,
        "comment": item.comment or "",
        "service": service
    }


@router.put("/items/{item_id}", response_model=CartItemRead)
def update_cart_item(
    item_id: int,
    item_data: CartItemUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    cart = get_or_create_cart(current_user.id, db)
    item = db.query(CartItem).filter(
        CartItem.id == item_id,
        CartItem.cart_id == cart.id
    ).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Запись не найдена")

    if item_data.quantity is not None:
        item.quantity = item_data.quantity
    if item_data.comment is not None:
        item.comment = item_data.comment.strip()

    db.commit()
    db.refresh(item)
    service = db.query(Service).filter(Service.id == item.service_id).first()
    return {
        "id": item.id,
        "cart_id": item.cart_id,
        "service_id": item.service_id,
        "quantity": item.quantity,
        "comment": item.comment or "",
        "service": service
    }


@router.delete("/items/{item_id}")
def delete_cart_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    cart = get_or_create_cart(current_user.id, db)
    item = db.query(CartItem).filter(
        CartItem.id == item_id,
        CartItem.cart_id == cart.id
    ).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Запись не найдена")

    db.delete(item)
    db.commit()
    return {"message": "Услуга удалена из корзины"}


@router.delete("/")
def clear_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    cart = get_or_create_cart(current_user.id, db)
    db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).delete(synchronize_session=False)
    db.commit()
    return {"message": "Корзина очищена"}

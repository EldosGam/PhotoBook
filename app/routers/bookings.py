from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.booking import Booking
from app.models.category import Category
from app.models.user import User
from app.schemas.booking import BookingCreate, BookingRead
from app.routers.auth import get_current_user

router = APIRouter(prefix="/bookings", tags=["Бронирования"])


def _serialize_booking(booking: Booking, cat_map: dict[int, str]) -> dict:
    return {
        "id": booking.id,
        "user_id": booking.user_id,
        "category_id": booking.category_id,
        "category_name": cat_map.get(booking.category_id, f"Категория №{booking.category_id}"),
        "full_name": booking.full_name,
        "phone": booking.phone,
        "city": booking.city,
        "address": booking.address,
        "booking_date": booking.booking_date,
        "comment": booking.comment,
        "booking_type": booking.booking_type,
        "status": booking.status,
        "created_at": booking.created_at,
    }


@router.post("/", response_model=BookingRead)
def create_booking(
    booking_data: BookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    category = db.query(Category).filter(Category.id == booking_data.category_id).first()
    if category is None:
        raise HTTPException(status_code=404, detail="Категория фотосессии не найдена")

    if booking_data.booking_date <= datetime.now():
        raise HTTPException(status_code=400, detail="Выберите будущую дату")

    new_booking = Booking(
        user_id=current_user.id,
        category_id=category.id,
        full_name=booking_data.full_name,
        phone=booking_data.phone,
        email=current_user.email,
        city=booking_data.city,
        address=booking_data.address,
        booking_date=booking_data.booking_date,
        comment=booking_data.comment,
        booking_type="admin",
        status="pending"
    )
    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)
    return _serialize_booking(new_booking, {category.id: category.name})


@router.get("/my", response_model=list[BookingRead])
def get_my_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    cat_map = {c.id: c.name for c in db.query(Category).all()}
    bookings = db.query(Booking).filter(
        Booking.user_id == current_user.id
    ).order_by(Booking.booking_date.desc()).all()
    return [_serialize_booking(b, cat_map) for b in bookings]


@router.put("/{booking_id}/cancel", response_model=BookingRead)
def cancel_my_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    booking = db.query(Booking).filter(
        Booking.id == booking_id,
        Booking.user_id == current_user.id
    ).first()
    if booking is None:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    if booking.status not in ("pending", "confirmed"):
        raise HTTPException(status_code=400, detail="Эту заявку уже нельзя отменить")

    booking.status = "cancelled"
    db.commit()
    db.refresh(booking)
    cat_map = {c.id: c.name for c in db.query(Category).all()}
    return _serialize_booking(booking, cat_map)

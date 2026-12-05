import json
import os
import zipfile
from datetime import datetime
from fastapi.responses import FileResponse

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.booking import Booking
from app.models.service import Service
from app.models.category import Category
from app.routers.auth import get_current_user


router = APIRouter(
    prefix="/admin",
    tags=["Администратор"]
)


def check_admin(user: User):
    if not user or getattr(user, "role", None) != "admin":
        raise HTTPException(
            status_code=403,
            detail="Доступ запрещён"
        )


@router.get("/dashboard")
def admin_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    check_admin(current_user)

    return {
        "users_count": db.query(User).count(),
        "services_count": db.query(Service).count(),
        "categories_count": db.query(Category).count(),
        "bookings_count": db.query(Booking).count()
    }


@router.get("/bookings")
def get_all_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    check_admin(current_user)

    return db.query(Booking).order_by(
        Booking.id.desc()
    ).all()


@router.put("/bookings/{booking_id}/status")
def update_booking_status(
    booking_id: int,
    status: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    check_admin(current_user)

    allowed_statuses = [
        "pending",
        "confirmed",
        "completed",
        "cancelled"
    ]

    if status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Недопустимый статус"
        )

    booking = db.query(Booking).filter(
        Booking.id == booking_id
    ).first()

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="Заявка не найдена"
        )

    booking.status = status

    db.commit()
    db.refresh(booking)

    return {
        "message": "Статус заявки обновлён",
        "booking_id": booking.id,
        "status": booking.status
    }


@router.get("/backup")
def download_project_backup(
    current_user: User = Depends(get_current_user)
):
    check_admin(current_user)

    backup_dir = os.path.join("app", "static", "backups")
    os.makedirs(backup_dir, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    zip_path = os.path.join(backup_dir, f"photobook_backup_{stamp}.zip")

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        if os.path.exists("photobook.db"):
            zf.write("photobook.db", "photobook.db")
        custom_cats = os.path.join("app", "static", "images", "categories", "custom")
        if os.path.isdir(custom_cats):
            for root, _, files in os.walk(custom_cats):
                for fn in files:
                    full = os.path.join(root, fn)
                    zf.write(full, os.path.relpath(full, "."))
        custom_revs = os.path.join("app", "static", "images", "reviews")
        if os.path.isdir(custom_revs):
            for root, _, files in os.walk(custom_revs):
                for fn in files:
                    full = os.path.join(root, fn)
                    zf.write(full, os.path.relpath(full, "."))

    return FileResponse(
        path=zip_path,
        filename=os.path.basename(zip_path),
        media_type="application/zip"
    )


from pydantic import BaseModel

CALC_CONFIG_PATH = os.path.join("app", "static", "calculator_config.json")

DEFAULT_CALC_CONFIG = {
    "categories": [
        {"name": "Портретная фотосессия", "base_price": 18000},
        {"name": "Семейная фотосессия", "base_price": 25000},
        {"name": "Романтическое свидание", "base_price": 21000},
        {"name": "Свадебная фотосессия", "base_price": 45000},
        {"name": "Қыз ұзату / Тұсау кесер", "base_price": 38000}
    ],
    "durations": [
        {"label": "1 час", "hours": 1, "multiplier": 1.0},
        {"label": "2 часа", "hours": 2, "multiplier": 1.8},
        {"label": "3 часа", "hours": 3, "multiplier": 2.6}
    ],
    "locations": [
        {"name": "Студия", "extra_price": 4000},
        {"name": "Улица / прогулка", "extra_price": 0},
        {"name": "Дома / выезд", "extra_price": 3000}
    ],
    "delivery_formats": [
        {"name": "Онлайн-галерея + цветокоррекция", "extra_price": 0},
        {"name": "Расширенная ретушь + галерея", "extra_price": 7000}
    ]
}

class CalculatorConfigPayload(BaseModel):
    categories: list[dict]
    durations: list[dict]
    locations: list[dict]
    delivery_formats: list[dict]

def _read_calc_config():
    if os.path.exists(CALC_CONFIG_PATH):
        try:
            with open(CALC_CONFIG_PATH, "r", encoding="utf-8") as cf:
                data = json.load(cf)
                if isinstance(data, dict):
                    return {
                        "categories": data.get("categories") or DEFAULT_CALC_CONFIG["categories"],
                        "durations": data.get("durations") or DEFAULT_CALC_CONFIG["durations"],
                        "locations": data.get("locations") or DEFAULT_CALC_CONFIG["locations"],
                        "delivery_formats": data.get("delivery_formats") or DEFAULT_CALC_CONFIG["delivery_formats"],
                    }
        except Exception:
            pass
    return DEFAULT_CALC_CONFIG

@router.get("/calculator-config")
def get_calculator_config():
    return _read_calc_config()

from fastapi import Body

@router.put("/calculator-config")
def save_calculator_config(
    payload: dict = Body(...),
    current_user: User = Depends(get_current_user)
):
    check_admin(current_user)
    try:
        os.makedirs(os.path.dirname(CALC_CONFIG_PATH), exist_ok=True)

        def _to_int(v, default=0):
            try:
                if v is None or str(v).strip() == "":
                    return default
                return int(float(str(v).replace(",", ".").strip()))
            except Exception:
                return default

        def _to_float(v, default=1.0):
            try:
                if v is None or str(v).strip() == "":
                    return default
                return float(str(v).replace(",", ".").strip())
            except Exception:
                return default

        cleaned = {
            "categories": [
                {
                    "name": str((item or {}).get("name", "")).strip(),
                    "base_price": _to_int((item or {}).get("base_price", 0), 0)
                }
                for item in (payload.get('categories') or [])
                if str((item or {}).get("name", "")).strip()
            ],
            "durations": [
                {
                    "label": str((item or {}).get("label", "")).strip(),
                    "hours": max(1, _to_int((item or {}).get("label", "1"), 1)),
                    "multiplier": _to_float((item or {}).get("multiplier", 1.0), 1.0)
                }
                for item in (payload.get('durations') or [])
                if str((item or {}).get("label", "")).strip()
            ],
            "locations": [
                {
                    "name": str((item or {}).get("name", "")).strip(),
                    "extra_price": _to_int((item or {}).get("extra_price", 0), 0)
                }
                for item in (payload.get('locations') or [])
                if str((item or {}).get("name", "")).strip()
            ],
            "delivery_formats": [
                {
                    "name": str((item or {}).get("name", "")).strip(),
                    "extra_price": _to_int((item or {}).get("extra_price", 0), 0)
                }
                for item in (payload.get('delivery_formats') or [])
                if str((item or {}).get("name", "")).strip()
            ]
        }

        with open(CALC_CONFIG_PATH, "w", encoding="utf-8") as cf:
            json.dump(cleaned, cf, ensure_ascii=False, indent=2)
        return cleaned
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Ошибка сохранения калькулятора: {exc}")

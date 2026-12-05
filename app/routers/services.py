from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.service import Service
from app.models.category import Category
from app.models.user import User
from app.schemas.service import ServiceCreate, ServiceRead
from app.routers.auth import get_current_user


router = APIRouter(prefix="/services", tags=["Услуги"])


def check_admin(user: User):
    if user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Доступ только для администратора"
        )


@router.get("/", response_model=list[ServiceRead])
def get_services(
    search: str = "",
    category_id: int | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    query = db.query(Service)

    if search:
        query = query.filter(
            Service.title.ilike(f"%{search}%")
        )

    if category_id is not None:
        query = query.filter(
            Service.category_id == category_id
        )

    if min_price is not None:
        query = query.filter(Service.price >= min_price)

    if max_price is not None:
        query = query.filter(Service.price <= max_price)

    return query.offset(skip).limit(min(limit, 100)).all()


@router.get("/{service_id}", response_model=ServiceRead)
def get_service(
    service_id: int,
    db: Session = Depends(get_db)
):
    service = db.query(Service).filter(
        Service.id == service_id
    ).first()

    if service is None:
        raise HTTPException(
            status_code=404,
            detail="Услуга не найдена"
        )

    return service


@router.post("/", response_model=ServiceRead)
def create_service(
    service_data: ServiceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    check_admin(current_user)

    category = db.query(Category).filter(
        Category.id == service_data.category_id
    ).first()

    if category is None:
        raise HTTPException(
            status_code=404,
            detail="Категория не найдена"
        )

    service = Service(**service_data.model_dump())

    db.add(service)
    db.commit()
    db.refresh(service)

    return service


@router.put("/{service_id}", response_model=ServiceRead)
def update_service(
    service_id: int,
    service_data: ServiceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    check_admin(current_user)

    service = db.query(Service).filter(
        Service.id == service_id
    ).first()

    if service is None:
        raise HTTPException(
            status_code=404,
            detail="Услуга не найдена"
        )

    category = db.query(Category).filter(
        Category.id == service_data.category_id
    ).first()

    if category is None:
        raise HTTPException(
            status_code=404,
            detail="Категория не найдена"
        )

    for key, value in service_data.model_dump().items():
        setattr(service, key, value)

    db.commit()
    db.refresh(service)

    return service


@router.delete("/{service_id}")
def delete_service(
    service_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    check_admin(current_user)

    service = db.query(Service).filter(
        Service.id == service_id
    ).first()

    if service is None:
        raise HTTPException(
            status_code=404,
            detail="Услуга не найдена"
        )

    db.delete(service)
    db.commit()

    return {"message": "Услуга успешно удалена"}

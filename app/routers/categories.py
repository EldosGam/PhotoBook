import os
import re
import uuid
from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.category import Category
from app.models.service import Service
from app.models.user import User
from app.schemas.category import CategoryCreate, CategoryRead
from app.routers.auth import get_current_user

router = APIRouter(prefix="/categories", tags=["Категории"])
templates = Jinja2Templates(directory="app/templates")

CATEGORY_DEFAULT_IMAGES = {
    "портрет": "/static/images/categories/portrait.jpg",
    "семейн": "/static/images/categories/family.jpg",
    "свадеб": "/static/images/categories/wedding.jpg",
    "ұзату": "/static/images/categories/kyz-uzatu.jpg",
    "узату": "/static/images/categories/kyz-uzatu.jpg",
    "кесер": "/static/images/categories/tusau-keser.jpg",
    "модель": "/static/images/categories/model.jpg",
    "свидан": "/static/images/categories/date.jpg",
    "предложен": "/static/images/categories/proposal.jpg",
}

ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def resolve_category_image(category: Category) -> str:
    if category.image and str(category.image).strip():
        return str(category.image).strip()
    name_lower = (category.name or "").lower()
    for key, path in CATEGORY_DEFAULT_IMAGES.items():
        if key in name_lower:
            return path
    return "/static/images/categories/portrait.jpg"


@router.get("/", response_model=list[CategoryRead])
def get_categories(db: Session = Depends(get_db)):
    items = db.query(Category).all()
    for item in items:
        item.image = resolve_category_image(item)
    return items


@router.post("/upload-image")
async def upload_category_image(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Нет доступа")

    orig_name = file.filename or "category.jpg"
    ext = os.path.splitext(orig_name)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTS:
        raise HTTPException(status_code=400, detail="Допустимы файлы JPG, JPEG, PNG, WEBP или GIF")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Файл пустой")
    if len(content) > 8 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Размер файла не должен превышать 8 МБ")

    upload_dir = os.path.join("app", "static", "images", "categories", "custom")
    os.makedirs(upload_dir, exist_ok=True)
    safe_stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", os.path.splitext(orig_name)[0])[:32] or "cat"
    filename = f"{safe_stem}_{uuid.uuid4().hex[:8]}{ext}"
    save_path = os.path.join(upload_dir, filename)
    with open(save_path, "wb") as out:
        out.write(content)

    return {"url": f"/static/images/categories/custom/{filename}"}


@router.get("/page/{category_id}")
def category_page(
    category_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    category = db.query(Category).filter(Category.id == category_id).first()
    if category is None:
        raise HTTPException(status_code=404, detail="Категория не найдена")

    category.image = resolve_category_image(category)

    name_lower = (category.name or "").lower()
    template_name = None
    if "портрет" in name_lower:
        template_name = "portrait.html"
    elif "семейн" in name_lower:
        template_name = "family.html"
    elif "свадеб" in name_lower:
        template_name = "wedding.html"
    elif "ұзату" in name_lower or "узату" in name_lower:
        template_name = "kyz_uzatu.html"
    elif "кесер" in name_lower:
        template_name = "tusau_keser.html"
    elif "модель" in name_lower:
        template_name = "model.html"
    elif "свидан" in name_lower:
        template_name = "date.html"
    elif "предложен" in name_lower:
        template_name = "proposal.html"

    category_services = db.query(Service).filter(Service.category_id == category.id).all()

    if template_name:
        return templates.TemplateResponse(
            request=request,
            name=template_name,
            context={"category": category, "services": category_services}
        )

    all_categories = db.query(Category).all()
    for c in all_categories:
        c.image = resolve_category_image(c)

    return templates.TemplateResponse(
        request=request,
        name="catalog.html",
        context={
            "category": category,
            "categories": all_categories,
            "services": category_services
        }
    )


@router.get("/{category_id}", response_model=CategoryRead)
def get_category(category_id: int, db: Session = Depends(get_db)):
    category = db.query(Category).filter(Category.id == category_id).first()
    if category is None:
        raise HTTPException(status_code=404, detail="Категория не найдена")
    category.image = resolve_category_image(category)
    return category


@router.post("/", response_model=CategoryRead)
def create_category(
    category_data: CategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Нет доступа")

    existing = db.query(Category).filter(Category.name == category_data.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Такая категория уже существует")

    data = category_data.model_dump()
    if data.get("image"):
        data["image"] = data["image"].strip()
    category = Category(**data)
    db.add(category)
    db.commit()
    db.refresh(category)
    category.image = resolve_category_image(category)
    return category


@router.put("/{category_id}", response_model=CategoryRead)
def update_category(
    category_id: int,
    category_data: CategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Нет доступа")

    category = db.query(Category).filter(Category.id == category_id).first()
    if category is None:
        raise HTTPException(status_code=404, detail="Категория не найдена")

    data = category_data.model_dump()
    if data.get("image"):
        data["image"] = data["image"].strip()
    for key, value in data.items():
        setattr(category, key, value)

    db.commit()
    db.refresh(category)
    category.image = resolve_category_image(category)
    return category


@router.delete("/{category_id}")
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Нет доступа")

    category = db.query(Category).filter(Category.id == category_id).first()
    if category is None:
        raise HTTPException(status_code=404, detail="Категория не найдена")

    db.delete(category)
    db.commit()
    return {"message": "Категория успешно удалена"}

from app.routers.auth import get_current_user
from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File
import os
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.review import Review
from app.models.user import User
from app.schemas.review import ReviewRead
from app.security import decode_access_token

router = APIRouter(prefix="/reviews", tags=["Отзывы"])
optional_security = HTTPBearer(auto_error=False)

UPLOAD_DIR = Path("app/static/images/reviews")
ALLOWED_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
MAX_IMAGE_BYTES = 8 * 1024 * 1024


def get_optional_user(
    credentials: HTTPAuthorizationCredentials = Depends(optional_security),
    db: Session = Depends(get_db)
) -> Optional[User]:
    if credentials is None:
        return None
    payload = decode_access_token(credentials.credentials)
    if payload is None:
        return None
    user_id = payload.get("sub")
    if user_id is None:
        return None
    return db.query(User).filter(User.id == int(user_id)).first()


@router.get("/", response_model=list[ReviewRead])
def list_reviews(db: Session = Depends(get_db)):
    return db.query(Review).order_by(Review.id.desc()).all()


@router.post("/", response_model=ReviewRead)
async def create_review(
    author_name: str = Form(""),
    category_name: str = Form(""),
    rating: int = Form(5),
    comment: str = Form(...),
    photo: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user)
):
    cleaned_comment = (comment or "").strip()
    if len(cleaned_comment) < 3:
        raise HTTPException(status_code=400, detail="Напишите отзыв (минимум 3 символа)")

    final_name = (author_name or "").strip()
    if not final_name and current_user is not None:
        final_name = current_user.username
    if len(final_name) < 2:
        raise HTTPException(status_code=400, detail="Укажите ваше имя (минимум 2 символа)")

    clamped_rating = max(1, min(5, int(rating)))
    photo_url = None

    if photo is not None and photo.filename:
        ext = os.path.splitext(photo.filename)[1].lower()
        if ext not in ALLOWED_EXTS:
            raise HTTPException(
                status_code=400,
                detail="Допустимые форматы фото: JPG, PNG, WEBP, GIF"
            )
        content = await photo.read()
        if len(content) > MAX_IMAGE_BYTES:
            raise HTTPException(status_code=400, detail="Размер фото не должен превышать 8 МБ")
        if len(content) > 0:
            UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
            filename = f"{uuid.uuid4().hex}{ext}"
            filepath = UPLOAD_DIR / filename
            with open(filepath, "wb") as out:
                out.write(content)
            photo_url = f"/static/images/reviews/{filename}"

    review = Review(
        user_id=current_user.id if current_user else None,
        author_name=final_name[:100],
        category_name=(category_name or "").strip()[:100] or None,
        rating=clamped_rating,
        comment=cleaned_comment,
        photo_url=photo_url,
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return review


@router.delete("/{review_id}")
def delete_review(
    review_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user)
):
    if current_user is None:
        raise HTTPException(status_code=401, detail="Необходима авторизация")

    review = db.query(Review).filter(Review.id == review_id).first()
    if review is None:
        raise HTTPException(status_code=404, detail="Отзыв не найден")

    if current_user.role != "admin" and review.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет прав на удаление этого отзыва")

    db.delete(review)
    db.commit()
    return {"message": "Отзыв удалён"}


@router.put("/{review_id}/visibility")
def toggle_review_visibility(
    review_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Нет доступа")

    review = db.query(Review).filter(Review.id == review_id).first()
    if review is None:
        raise HTTPException(status_code=404, detail="Отзыв не найден")

    current_val = getattr(review, "is_published", True)
    review.is_published = not bool(current_val)
    db.commit()
    db.refresh(review)
    return {"id": review.id, "is_published": review.is_published}

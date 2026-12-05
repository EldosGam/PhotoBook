from fastapi import FastAPI, Request, Depends, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse, FileResponse
from sqlalchemy.orm import Session

from app.database import engine, Base, get_db, SessionLocal, ensure_schema_columns
from app import models
from app.models.service import Service
from app.models.category import Category
from app.models.review import Review

from app.routers import (
    auth,
    services,
    categories,
    cart,
    orders,
    admin,
    bookings,
    reviews
)

Base.metadata.create_all(bind=engine)
ensure_schema_columns()

app = FastAPI(
    title="PhotoBook",
    description="Веб-платформа для бронирования услуг фотографа",
    version="1.0.0"
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

app.include_router(auth.router)
app.include_router(services.router)
app.include_router(categories.router)
app.include_router(cart.router)
app.include_router(orders.router)
app.include_router(admin.router)
app.include_router(bookings.router)
app.include_router(reviews.router)


def seed_data():
    db = SessionLocal()
    try:
        default_categories = [
            ("Портретная фотосессия", "Индивидуальные портреты и студийная съёмка."),
            ("Свадебная фотосессия", "Красивые свадебные истории."),
            ("Қыз ұзату", "Казахские традиции и памятные моменты."),
            ("Тұсау кесер", "Первые шаги малыша и семейный праздник."),
            ("Модельная фотосессия", "Fashion, модельное портфолио и стиль."),
            ("Романтическое свидание", "Незабываемая фотосессия для двоих."),
            ("Предложение руки и сердца", "Запечатлейте самый важный момент."),
            ("Семейная фотосессия", "Тёплые семейные фотографии."),
        ]
        for name, desc in default_categories:
            if not db.query(Category).filter(Category.name == name).first():
                db.add(Category(name=name, description=desc))
        db.commit()

        cats = {c.name: c.id for c in db.query(Category).all()}
        if db.query(Service).count() == 0 and cats:
            sample_services = [
                Service(
                    title="Студийный портрет «Базовый»",
                    description="1 час съёмки в студии, подбор света, 15 фото в ретуши.",
                    price=18000,
                    duration=1,
                    image="/static/images/portrait/portrait2.jpeg",
                    category_id=cats.get("Портретная фотосессия", list(cats.values())[0]),
                ),
                Service(
                    title="Свадебный пакет «Классика»",
                    description="3 часа съёмки (ЗАГС + прогулка), 120 фото в цветокоррекции.",
                    price=45000,
                    duration=3,
                    image="/static/images/categories_wedding/wedding1.jpeg",
                    category_id=cats.get("Свадебная фотосессия", list(cats.values())[0]),
                ),
                Service(
                    title="Семейная прогулка",
                    description="1.5 часа съёмки на природе или в студии, тёплые кадры всей семьи.",
                    price=25000,
                    duration=2,
                    image="/static/images/categories_family/family1.jpeg",
                    category_id=cats.get("Семейная фотосессия", list(cats.values())[0]),
                ),
                Service(
                    title="Фотосессия «Романтическое свидание»",
                    description="1 час съёмки для пары в живописной локации или студии.",
                    price=21000,
                    duration=1,
                    image="/static/images/categories_date/data1.jpeg",
                    category_id=cats.get("Романтическое свидание", list(cats.values())[0]),
                ),
            ]
            db.add_all(sample_services)
            db.commit()

        if db.query(Review).count() == 0:
            initial_reviews = [
                Review(
                    author_name="Алина",
                    category_name="Портретная фотосессия",
                    rating=5,
                    comment="Очень понравилась идея фотосессии! Получились красивые и нежные фотографии на светлом фоне.",
                    photo_url="/static/images/portrait/portrait2.jpeg",
                ),
                Review(
                    author_name="Данияр",
                    category_name="Свадебная фотосессия",
                    rating=5,
                    comment="Удобно выбрать фотосессию и оставить заявку. Всё понятно, быстро и профессионально.",
                    photo_url="/static/images/categories_wedding/wedding1.jpeg",
                ),
                Review(
                    author_name="Мадина",
                    category_name="Семейная фотосессия",
                    rating=5,
                    comment="Красивые фотографии и очень тёплая атмосфера во время съёмки. Дети чувствовали себя свободно!",
                    photo_url="/static/images/categories_family/family1.jpeg",
                ),
                Review(
                    author_name="Аружан",
                    category_name="Романтическое свидание",
                    rating=5,
                    comment="Давно хотела атмосферную съёмку для двоих. Остались в полном восторге от кадров!",
                    photo_url="/static/images/categories_date/data1.jpeg",
                ),
            ]
            db.add_all(initial_reviews)
            db.commit()
    finally:
        db.close()


seed_data()


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return FileResponse("app/static/images/categories/portrait.jpg")


@app.get("/")
def home(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/health")
def health_check():
    return {"status": "OK"}


@app.get("/about")
def about_page(request: Request):
    return templates.TemplateResponse(request=request, name="about.html")


@app.get("/catalog")
def catalog_page(request: Request, db: Session = Depends(get_db)):
    from app.routers.categories import resolve_category_image
    categories_list = db.query(Category).all()
    for c in categories_list:
        c.image = resolve_category_image(c)
    services_list = db.query(Service).all()
    return templates.TemplateResponse(
        request=request,
        name="catalog.html",
        context={"categories": categories_list, "services": services_list}
    )


@app.get("/category/{category_id}")
def old_category_url(category_id: int):
    return RedirectResponse(url=f"/categories/page/{category_id}", status_code=307)


@app.get("/register")
def register_page(request: Request):
    return templates.TemplateResponse(request=request, name="register.html")


@app.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse(request=request, name="login.html")


@app.get("/cart")
def cart_page(request: Request):
    return templates.TemplateResponse(request=request, name="cart.html")


@app.get("/profile")
def profile_page(request: Request):
    return templates.TemplateResponse(request=request, name="profile.html")


@app.get("/booking/{service_id}")
def booking_page(service_id: int, request: Request, db: Session = Depends(get_db)):
    service = db.query(Service).filter(Service.id == service_id).first()
    if service is None:
        raise HTTPException(status_code=404, detail="Фотосессия не найдена")

    categories_list = db.query(Category).all()
    services_list = db.query(Service).all()
    services_data = [{"id": item.id, "category_id": item.category_id} for item in services_list]

    return templates.TemplateResponse(
        request=request,
        name="booking.html",
        context={"service": service, "categories": categories_list, "services": services_data}
    )


@app.get("/my-bookings")
def my_bookings_page(request: Request):
    return templates.TemplateResponse(request=request, name="my_bookings.html")


@app.get("/admin")
def admin_page(request: Request):
    return templates.TemplateResponse(request=request, name="admin.html")

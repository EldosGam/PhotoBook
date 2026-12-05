from fastapi import FastAPI

from app.database import engine, Base
from app import models
from app.routers import (
    auth,
    services,
    categories,
    cart,
    orders,
    admin
)

# Создание таблиц базы данных
Base.metadata.create_all(bind=engine)

# Создание приложения
app = FastAPI(
    title="PhotoBook",
    description="Веб-платформа для бронирования услуг фотографа",
    version="1.0.0"
)

# Подключение разделов сайта
app.include_router(auth.router)
app.include_router(services.router)
app.include_router(categories.router)
app.include_router(cart.router)
app.include_router(orders.router)
app.include_router(admin.router)


@app.get("/")
def home():
    return {"message": "Добро пожаловать в PhotoBook!"}


@app.get("/health")
def health_check():
    return {"status": "OK"}

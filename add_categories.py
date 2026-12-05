
from app.database import SessionLocal
from app.models.category import Category

categories = [
    {
        "name": "Портретная фотосессия",
        "description": "Индивидуальные портреты и студийная съёмка."
    },
    {
        "name": "Свадебная фотосессия",
        "description": "Красивые свадебные истории."
    },
    {
        "name": "Қыз ұзату",
        "description": "Казахские традиции и памятные моменты."
    },
    {
        "name": "Тұсау кесер",
        "description": "Первые шаги малыша и семейный праздник."
    },
    {
        "name": "Модельная фотосессия",
        "description": "Fashion, модельное портфолио и стиль."
    },
    {
        "name": "Романтическое свидание",
        "description": "Незабываемая фотосессия для двоих."
    },
    {
        "name": "Предложение руки и сердца",
        "description": "Запечатлейте самый важный момент."
    },
    {
        "name": "Семейная фотосессия",
        "description": "Тёплые семейные фотографии."
    }
]

db = SessionLocal()

try:
    for item in categories:
        exists = db.query(Category).filter(
            Category.name == item["name"]
        ).first()

        if not exists:
            db.add(Category(**item))

    db.commit()
    print("8 категорий успешно добавлены!")

finally:
    db.close()

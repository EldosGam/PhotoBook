from app.database import SessionLocal
from app.models.user import User

db = SessionLocal()

users = db.query(User).all()

for user in users:
    print(
        "ID:", user.id,
        "| Имя:", user.username,
        "| Email:", user.email,
        "| Роль:", user.role
    )

db.close()
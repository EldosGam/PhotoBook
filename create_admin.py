
from app.database import SessionLocal
from app.models.user import User

db = SessionLocal()

try:
    email = input("Введите email зарегистрированного пользователя: ").strip().lower()

    user = db.query(User).filter(
        User.email == email
    ).first()

    if user is None:
        print("Пользователь не найден. Сначала зарегистрируйтесь.")
    else:
        user.role = "admin"
        db.commit()

        print("Администратор успешно создан!")
        print("Email:", user.email)
        print("Роль:", user.role)

finally:
    db.close()

from app.database import SessionLocal
from app.models.user import User

db = SessionLocal()

client = db.query(User).filter(
    User.email == "eldos@test.com"
).first()

admin = db.query(User).filter(
    User.email == "brawlstarskrytoi173@gmail.com"
).first()

if client:
    client.role = "user"

if admin:
    admin.role = "admin"

db.commit()
db.close()

print("Роли успешно исправлены!")
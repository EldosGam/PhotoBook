
import sqlite3
import shutil
from pathlib import Path

DB = Path("photobook.db")
BACKUP = Path("photobook_backup_before_final.db")

if not DB.exists():
    raise FileNotFoundError("photobook.db не найдена")

if not BACKUP.exists():
    shutil.copy2(DB, BACKUP)
    print("Резервная копия создана:", BACKUP)

conn = sqlite3.connect(DB)

try:
    conn.execute("PRAGMA foreign_keys = OFF")
    conn.execute("BEGIN")

    columns = [
        row[1]
        for row in conn.execute("PRAGMA table_info(bookings)")
    ]

    required = [
        "id", "user_id", "category_id", "full_name",
        "phone", "email", "city", "address",
        "booking_date", "comment", "booking_type",
        "status", "created_at"
    ]

    missing = [name for name in required if name not in columns]

    if missing:
        raise Exception(f"Не хватает столбцов: {missing}")

    old_count = conn.execute(
        "SELECT COUNT(*) FROM bookings"
    ).fetchone()[0]

    invalid = conn.execute("""
        SELECT COUNT(*) FROM bookings
        WHERE category_id IS NULL
    """).fetchone()[0]

    if invalid:
        raise Exception(
            f"Найдено заявок без категории: {invalid}"
        )

    conn.execute("""
        CREATE TABLE bookings_new (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id),
            category_id INTEGER NOT NULL REFERENCES categories(id),
            full_name VARCHAR(100) NOT NULL,
            phone VARCHAR(30) NOT NULL,
            email VARCHAR(100) NOT NULL,
            city VARCHAR(100) NOT NULL,
            address VARCHAR(255) NOT NULL,
            booking_date DATETIME NOT NULL,
            comment TEXT,
            booking_type VARCHAR(20) DEFAULT 'admin',
            status VARCHAR(30) DEFAULT 'pending',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.execute("""
        INSERT INTO bookings_new (
            id, user_id, category_id, full_name, phone,
            email, city, address, booking_date,
            comment, booking_type, status, created_at
        )
        SELECT
            id, user_id, category_id, full_name, phone,
            email, city, address, booking_date,
            comment, booking_type, status, created_at
        FROM bookings
    """)

    conn.execute("DROP TABLE bookings")
    conn.execute(
        "ALTER TABLE bookings_new RENAME TO bookings"
    )

    conn.execute(
        "CREATE INDEX ix_bookings_id ON bookings(id)"
    )

    new_count = conn.execute(
        "SELECT COUNT(*) FROM bookings"
    ).fetchone()[0]

    if old_count != new_count:
        raise Exception("Количество заявок не совпадает!")

    conn.commit()
    print("Миграция успешно завершена!")
    print("Сохранено заявок:", new_count)

except Exception:
    conn.rollback()
    raise

finally:
    conn.close()

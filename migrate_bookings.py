import sqlite3

DB_NAME = "photobook.db"

conn = sqlite3.connect(DB_NAME)
cursor = conn.cursor()

# Проверяем структуру таблицы
columns = [
    row[1]
    for row in cursor.execute("PRAGMA table_info(bookings)").fetchall()
]

# Добавляем category_id, если его ещё нет
if "category_id" not in columns:
    cursor.execute("""
        ALTER TABLE bookings
        ADD COLUMN category_id INTEGER
    """)

# Переносим категорию из старой услуги
cursor.execute("""
    UPDATE bookings
    SET category_id = (
        SELECT services.category_id
        FROM services
        WHERE services.id = bookings.service_id
    )
    WHERE category_id IS NULL
""")

# Проверяем, остались ли заявки без категории
cursor.execute("""
    SELECT id, service_id
    FROM bookings
    WHERE category_id IS NULL
""")

unmatched = cursor.fetchall()

print("Заявки без категории:", unmatched)

# Проверяем итоговую структуру
print("\nСтруктура таблицы bookings:")
for row in cursor.execute("PRAGMA table_info(bookings)").fetchall():
    print(row)

conn.commit()
conn.close()

print("\nМиграция завершена!")
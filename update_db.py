
import sqlite3

connection = sqlite3.connect("photobook.db")

cursor = connection.cursor()

columns = [
    row[1] for row in cursor.execute(
        "PRAGMA table_info(bookings)"
    ).fetchall()
]

if "full_name" not in columns:
    cursor.execute(
        "ALTER TABLE bookings ADD COLUMN full_name VARCHAR(100) NOT NULL DEFAULT ''"
    )
    print("Поле full_name успешно добавлено!")
else:
    print("Поле full_name уже существует.")

connection.commit()
connection.close()

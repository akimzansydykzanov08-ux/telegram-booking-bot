import sqlite3

DB_NAME = "booking.db"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        service TEXT NOT NULL,
        date TEXT NOT NULL,
        time TEXT NOT NULL,
        created_at TEXT NOT NULL
        )
        """)
        print("База данных подключена!")

def add_booking(name: str, service: str, date: str, time: str):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()

        no_time_stub ="не указано"

        cursor.execute("""
        INSERT INTO bookings (name, service, date, time, created_at)
        VALUES (?, ?, ?, ?, ?)""",
        (name, service, date, time, no_time_stub))

        print(f"в базу данных успешно добавлена запись {name}")

def is_time_busy(date: str, time: str)-> bool:
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()

        cursor.execute("""
        SELECT id FROM bookings WHERE date = ? AND time = ?""", (date, time))

        row = cursor.fetchone()

        return row is not None



import sqlite3
from pathlib import Path

# Database location
DATA_FOLDER = Path(__file__).resolve().parent / "data"
DB_PATH = DATA_FOLDER / "motorpool.db"


def get_db_connection():
    DATA_FOLDER.mkdir(exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    return conn


def init_db():
    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS equipment (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bumper_number TEXT NOT NULL UNIQUE,
            vehicle_type TEXT NOT NULL,
            model TEXT NOT NULL,
            nsn TEXT,
            serial_number TEXT,
            mileage INTEGER DEFAULT 0,
            operating_hours REAL DEFAULT 0,
            status TEXT DEFAULT 'Not assessed',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("MotorPool database initialized successfully.")
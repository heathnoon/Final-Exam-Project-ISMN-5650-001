import sqlite3
from pathlib import Path
DB_PATH = Path(__file__).resolve().parent / 'data' / 'motorpool.db'

def get_db_connection():
    DB_PATH.parent.mkdir(exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    return db

def init_db():
    with get_db_connection() as db:
        db.executescript('''
        CREATE TABLE IF NOT EXISTS equipment(id INTEGER PRIMARY KEY AUTOINCREMENT, bumper_number TEXT NOT NULL UNIQUE, vehicle_type TEXT NOT NULL, model TEXT NOT NULL, nsn TEXT, serial_number TEXT, mileage INTEGER DEFAULT 0, operating_hours REAL DEFAULT 0, status TEXT DEFAULT 'Not assessed', created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS bii(id INTEGER PRIMARY KEY, equipment_id INTEGER NOT NULL REFERENCES equipment(id), item TEXT NOT NULL, required INTEGER NOT NULL, on_hand INTEGER NOT NULL DEFAULT 0, condition TEXT NOT NULL DEFAULT 'Not assessed', UNIQUE(equipment_id,item));
        CREATE TABLE IF NOT EXISTS inspections(id INTEGER PRIMARY KEY, equipment_id INTEGER NOT NULL REFERENCES equipment(id), inspector TEXT NOT NULL, results TEXT NOT NULL, notes TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS maintenance(id INTEGER PRIMARY KEY, equipment_id INTEGER NOT NULL REFERENCES equipment(id), description TEXT NOT NULL, due_date TEXT, status TEXT NOT NULL DEFAULT 'Open', resolution TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        ''')

if __name__ == '__main__':
    init_db()

import sqlite3, os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "items.db")

connection = sqlite3.connect(DB_PATH)

connection.execute("""
    CREATE TABLE IF NOT EXISTS items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT NOT NULL,
        date_found TEXT NOT NULL,
        location TEXT NOT NULL,
        claimed INTEGER NOT NULL DEFAULT 0
    )
""")

connection.execute("""
    CREATE TABLE IF NOT EXISTS claims (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item_id INTEGER NOT NULL,
        claimant_name TEXT NOT NULL,
        claimant_email TEXT NOT NULL,
        proof TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending',
        FOREIGN KEY (item_id) REFERENCES items (id)
    )
    
""")

connection.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'student'
    )
""")

connection.execute(
    "INSERT INTO items (name, description, date_found, location) VALUES (?, ?, ?, ?)",
    ("water bottle", "pink 32oz owala with flower sticker", "2026-10-18", "classroom 42B")
)

connection.execute(
    "INSERT INTO items (name, description, date_found, location) VALUES (?, ?, ?, ?)",
    ("calculator", "texas instrument ti-84 plus ce", "2026-11-09", "classroom 307")
)
connection.execute(
    "INSERT INTO items (name, description, date_found, location) VALUES (?, ?, ?, ?)",
    ("id card", "school id card with name stephanie lee", "2026-09-24", "3rd floor women's bathroom")
)
connection.commit()
connection.close()
import sqlite3, os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "items.db")


def init_db(path=DB_PATH):
    connection = sqlite3.connect(path)
    try:
        connection.execute("BEGIN IMMEDIATE")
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


        if not connection.execute("SELECT 1 FROM items LIMIT 1").fetchone():
            connection.executemany(
                "INSERT INTO items (name, description, date_found, location) VALUES (?, ?, ?, ?)",
                [
                    ("Water bottle", "Pink 32 oz Owala with a flower sticker", "2026-10-18", "Classroom 42B"),
                    ("Calculator", "Texas Instruments TI-84 Plus CE", "2026-11-09", "Classroom 307"),
                    ("Student ID card", "Mercy University student ID", "2026-09-24", "Third floor restroom")
                ])
        connection.commit()
    finally:
        connection.close()


if __name__ == "__main__":
    init_db()

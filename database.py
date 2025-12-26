import sqlite3

db = sqlite3.connect("mxlf.db")
cursor = db.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS arrestos (
    user_id INTEGER,
    fin TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS warns (
    user_id INTEGER,
    motivo TEXT
)
""")

db.commit()

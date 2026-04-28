import sqlite3

conn = sqlite3.connect("inventory.db")
cur = conn.cursor()

try:
    cur.execute("ALTER TABLE items ADD COLUMN estimate INTEGER NOT NULL DEFAULT 0")
    print("Added estimate column")
except Exception as e:
    print("Estimate column:", e)

try:
    cur.execute("ALTER TABLE items ADD COLUMN restock INTEGER NOT NULL DEFAULT 0")
    print("Added restock column")
except Exception as e:
    print("Restock column:", e)

conn.commit()
conn.close()

print("Done.")
import sqlite3
import os
import shutil

DB_FILE = "expenses.db"
PHOTO_DIR = "bill_photos"

def init_db():
    os.makedirs(PHOTO_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_FILE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount REAL NOT NULL,
            note TEXT,
            category TEXT,
            date TEXT NOT NULL,
            photo_path TEXT
        )
    """)
    conn.commit()
    conn.close()

def save_expense(amount, note, category, date, photo_src=None):
    conn = sqlite3.connect(DB_FILE)
    photo_dest = None
    if photo_src:
        ext = os.path.splitext(photo_src)[1]
        photo_dest = os.path.join(PHOTO_DIR, f"{date}_{note[:10]}{ext}".replace(" ", "_"))
        shutil.copy(photo_src, photo_dest)
    conn.execute(
        "INSERT INTO expenses (amount, note, category, date, photo_path) VALUES (?,?,?,?,?)",
        (amount, note, category, date, photo_dest)
    )
    conn.commit()
    conn.close()

def get_all_expenses():
    conn = sqlite3.connect(DB_FILE)
    rows = conn.execute("SELECT * FROM expenses ORDER BY date DESC").fetchall()
    conn.close()
    return rows

def get_expenses_by_month(month_str):
    conn = sqlite3.connect(DB_FILE)
    rows = conn.execute(
        "SELECT * FROM expenses WHERE date LIKE ? ORDER BY date DESC",
        (f"{month_str}%",)
    ).fetchall()
    conn.close()
    return rows

def update_expense(expense_id, amount, note, category, date):
    conn = sqlite3.connect(DB_FILE)
    conn.execute(
        "UPDATE expenses SET amount=?, note=?, category=?, date=? WHERE id=?",
        (amount, note, category, date, expense_id)
    )
    conn.commit()
    conn.close()

def delete_expense(expense_id):
    conn = sqlite3.connect(DB_FILE)
    conn.execute("DELETE FROM expenses WHERE id=?", (expense_id,))
    conn.commit()
    conn.close()

def get_monthly_totals():
    conn = sqlite3.connect(DB_FILE)
    rows = conn.execute("""
        SELECT strftime('%Y-%m', date) as month, SUM(amount)
        FROM expenses
        GROUP BY month
        ORDER BY month
    """).fetchall()
    conn.close()
    return rows

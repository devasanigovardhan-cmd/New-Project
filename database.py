
import sqlite3

DB_NAME = "fintrack.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                category TEXT NOT NULL,
                type TEXT NOT NULL,
                amount REAL NOT NULL,
                description TEXT DEFAULT ''
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                category TEXT PRIMARY KEY,
                amount REAL NOT NULL
            )
        """)


def add_transaction(date, category, type_, amount, description=""):
    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO transactions
            (date, category, type, amount, description)
            VALUES (?, ?, ?, ?, ?)
        """, (date, category, type_, amount, description))
        return cursor.lastrowid


def get_transactions():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM transactions
            ORDER BY date DESC, id DESC
        """).fetchall()
        return [dict(row) for row in rows]


def delete_transaction(transaction_id):
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM transactions WHERE id = ?",
            (transaction_id,)
        )
        return cursor.rowcount > 0


def update_transaction(
    transaction_id, date, category, type_, amount, description
):
    with get_connection() as conn:
        cursor = conn.execute("""
            UPDATE transactions
            SET date=?, category=?, type=?, amount=?, description=?
            WHERE id=?
        """, (
            date, category, type_, amount, description, transaction_id
        ))
        return cursor.rowcount > 0


def set_budget(category, amount):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO budgets (category, amount)
            VALUES (?, ?)
            ON CONFLICT(category)
            DO UPDATE SET amount=excluded.amount
        """, (category, amount))


def get_budgets():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM budgets ORDER BY category"
        ).fetchall()
        return [dict(row) for row in rows]

import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "../db/openclaw.db")


def _conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message TEXT NOT NULL,
            due TEXT,
            done INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)
    conn.commit()
    return conn


def add_reminder(message: str, due: str = "") -> dict:
    with _conn() as conn:
        cur = conn.execute(
            "INSERT INTO reminders (message, due) VALUES (?, ?)",
            (message, due or None),
        )
        return {"id": cur.lastrowid, "message": message, "due": due or "no deadline"}


def list_reminders(include_done: bool = False) -> list[dict]:
    with _conn() as conn:
        if include_done:
            rows = conn.execute("SELECT * FROM reminders ORDER BY due ASC, created_at ASC").fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM reminders WHERE done = 0 ORDER BY due ASC, created_at ASC"
            ).fetchall()
    return [dict(r) for r in rows]


def complete_reminder(reminder_id: int) -> dict:
    with _conn() as conn:
        conn.execute("UPDATE reminders SET done = 1 WHERE id = ?", (reminder_id,))
        row = conn.execute("SELECT * FROM reminders WHERE id = ?", (reminder_id,)).fetchone()
    if not row:
        return {"error": f"Reminder {reminder_id} not found"}
    return {"completed": True, "reminder": dict(row)}


def delete_reminder(reminder_id: int) -> dict:
    with _conn() as conn:
        conn.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
    return {"deleted": reminder_id}

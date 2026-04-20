import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "../db/openclaw.db")

STATUSES = {"interested", "applied", "phone_screen", "interview", "offer", "rejected", "withdrawn"}


def _conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            url TEXT,
            status TEXT DEFAULT 'interested',
            notes TEXT,
            applied_at TEXT,
            updated_at TEXT DEFAULT (datetime('now')),
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)
    conn.commit()
    return conn


def add_job(company: str, role: str, url: str = "", notes: str = "") -> dict:
    with _conn() as conn:
        cur = conn.execute(
            "INSERT INTO jobs (company, role, url, notes) VALUES (?, ?, ?, ?)",
            (company, role, url or None, notes or None),
        )
        return {"id": cur.lastrowid, "company": company, "role": role, "status": "interested"}


def list_jobs(status: str = "") -> list[dict]:
    with _conn() as conn:
        if status:
            rows = conn.execute(
                "SELECT * FROM jobs WHERE status = ? ORDER BY updated_at DESC", (status,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM jobs WHERE status NOT IN ('rejected','withdrawn') ORDER BY updated_at DESC"
            ).fetchall()
    return [dict(r) for r in rows]


def update_job(job_id: int, status: str = "", notes: str = "") -> dict:
    if status and status not in STATUSES:
        return {"error": f"Invalid status. Choose from: {', '.join(sorted(STATUSES))}"}
    with _conn() as conn:
        if status and notes:
            conn.execute(
                "UPDATE jobs SET status=?, notes=?, updated_at=datetime('now') WHERE id=?",
                (status, notes, job_id),
            )
        elif status:
            conn.execute(
                "UPDATE jobs SET status=?, updated_at=datetime('now') WHERE id=?",
                (status, job_id),
            )
        elif notes:
            conn.execute(
                "UPDATE jobs SET notes=?, updated_at=datetime('now') WHERE id=?",
                (notes, job_id),
            )
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if not row:
        return {"error": f"Job {job_id} not found"}
    return dict(row)

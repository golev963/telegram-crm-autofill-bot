import sqlite3
from datetime import datetime
from typing import Optional
from app.config import DB_PATH
from app.models import LeadCreate, LeadInDB


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables if they don't exist."""
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS leads (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at  TEXT    NOT NULL,
                full_name   TEXT    NOT NULL,
                phone       TEXT    NOT NULL,
                tg_username TEXT    NOT NULL,
                status      TEXT    NOT NULL DEFAULT 'pending',
                error_text  TEXT
            )
        """)
        conn.commit()


def create_lead(data: LeadCreate) -> LeadInDB:
    """Insert a new lead and return it with assigned id."""
    now = datetime.utcnow().isoformat()
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO leads (created_at, full_name, phone, tg_username, status)
            VALUES (?, ?, ?, ?, 'pending')
            """,
            (now, data.full_name, data.phone, data.tg_username),
        )
        conn.commit()
        lead_id = cursor.lastrowid

    return get_lead(lead_id)


def get_lead(lead_id: int) -> LeadInDB:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM leads WHERE id = ?", (lead_id,)
        ).fetchone()
    if row is None:
        raise ValueError(f"Lead {lead_id} not found")
    return LeadInDB(
        id=row["id"],
        created_at=datetime.fromisoformat(row["created_at"]),
        full_name=row["full_name"],
        phone=row["phone"],
        tg_username=row["tg_username"],
        status=row["status"],
        error_text=row["error_text"],
    )


def update_lead_status(
    lead_id: int,
    status: str,
    error_text: Optional[str] = None,
) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE leads SET status = ?, error_text = ? WHERE id = ?",
            (status, error_text, lead_id),
        )
        conn.commit()

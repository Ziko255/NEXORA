from database import conn
from datetime import date as date_type


def _ensure_table():
    """Create vacation_weeks table if it doesn't exist."""
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS vacation_weeks (
            id           SERIAL PRIMARY KEY,
            title        VARCHAR(255) NOT NULL,
            start_date   DATE NOT NULL,
            end_date     DATE NOT NULL,
            description  TEXT,
            created_by   VARCHAR(100),
            created_at   TIMESTAMP DEFAULT NOW()
        )
    """)
    cur.close()


def _row(r) -> dict:
    cols = ["id", "title", "start_date", "end_date", "description", "created_by", "created_at"]
    d = dict(zip(cols, r))
    d["start_date"] = str(d["start_date"])
    d["end_date"]   = str(d["end_date"])
    if d["created_at"]:
        d["created_at"] = str(d["created_at"])
    return d


def list_vacation_weeks() -> list:
    cur = conn.cursor()
    cur.execute("""
        SELECT id, title, start_date, end_date, description, created_by, created_at
        FROM vacation_weeks ORDER BY start_date DESC
    """)
    rows = cur.fetchall()
    cur.close()
    return [_row(r) for r in rows]


def create_vacation_week(data: dict) -> dict:
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO vacation_weeks (title, start_date, end_date, description, created_by)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id, title, start_date, end_date, description, created_by, created_at
    """, (data["title"], data["start_date"], data["end_date"],
          data.get("description"), data.get("created_by")))
    row = cur.fetchone()
    cur.close()
    return _row(row)


def delete_vacation_week(vid: int) -> bool:
    cur = conn.cursor()
    cur.execute("DELETE FROM vacation_weeks WHERE id = %s RETURNING id", (vid,))
    row = cur.fetchone()
    cur.close()
    return bool(row)


def is_vacation_date(check_date) -> bool:
    """Return True if check_date falls within any vacation week."""
    if isinstance(check_date, str):
        check_date = date_type.fromisoformat(check_date)
    cur = conn.cursor()
    cur.execute("""
        SELECT id FROM vacation_weeks
        WHERE start_date <= %s AND end_date >= %s
    """, (check_date, check_date))
    row = cur.fetchone()
    cur.close()
    return bool(row)


def get_vacation_for_date(check_date) -> dict | None:
    """Return the vacation week that contains check_date, or None."""
    if isinstance(check_date, str):
        check_date = date_type.fromisoformat(check_date)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, title, start_date, end_date, description, created_by, created_at
        FROM vacation_weeks
        WHERE start_date <= %s AND end_date >= %s
        LIMIT 1
    """, (check_date, check_date))
    row = cur.fetchone()
    cur.close()
    return _row(row) if row else None


def get_current_vacation() -> dict | None:
    """Return the active vacation week (covering today), or None."""
    cur = conn.cursor()
    cur.execute("""
        SELECT id, title, start_date, end_date, description, created_by, created_at
        FROM vacation_weeks
        WHERE start_date <= CURRENT_DATE AND end_date >= CURRENT_DATE
        LIMIT 1
    """)
    row = cur.fetchone()
    cur.close()
    return _row(row) if row else None

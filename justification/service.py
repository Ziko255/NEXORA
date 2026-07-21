from database import cursor, conn
from utils.file_security import delete_file


# ── create ────────────────────────────────────────────────────────────────────

def create(student_id: int, attendance_id: int, reason: str,
           file_name: str | None = None) -> dict:
    cursor.execute(
        """
        INSERT INTO justifications (student_id, attendance_id, reason, file_path)
        VALUES (%s, %s, %s, %s)
        RETURNING id, student_id, attendance_id, reason, file_path,
                  status, reviewed_at, created_at
        """,
        (student_id, attendance_id, reason, file_name),
    )
    return _row(cursor.fetchone())


# ── read ──────────────────────────────────────────────────────────────────────

def get_by_student(student_id: int) -> list[dict]:
    cursor.execute(
        """
        SELECT j.id, j.student_id, j.attendance_id, j.reason, j.file_path,
               j.status, j.reviewed_at, j.created_at,
               a.date, a.time
        FROM justifications j
        LEFT JOIN attendance a ON a.id = j.attendance_id
        WHERE j.student_id = %s
        ORDER BY j.created_at DESC
        """,
        (student_id,),
    )
    return [_row_full(r) for r in cursor.fetchall()]


def get_all(status_filter: str | None = None) -> list[dict]:
    sql = """
        SELECT j.id, j.student_id, j.attendance_id, j.reason, j.file_path,
               j.status, j.reviewed_at, j.created_at,
               s.first_name, s.last_name, a.date, a.time,
               j.reviewer_comment
        FROM justifications j
        JOIN students s   ON s.id = j.student_id
        LEFT JOIN attendance a ON a.id = j.attendance_id
    """
    params = []
    if status_filter:
        sql += " WHERE j.status = %s"
        params.append(status_filter)
    sql += " ORDER BY j.created_at DESC"

    cursor.execute(sql, params)
    return [_row_admin(r) for r in cursor.fetchall()]


def get_by_session(session_id: int) -> list[dict]:
    cur = conn.cursor()
    cur.execute(
        """
        SELECT j.id, j.student_id, j.attendance_id, j.reason, j.file_path,
               j.status, j.reviewed_at, j.created_at,
               s.first_name, s.last_name, a.date, a.time,
               j.reviewer_comment
        FROM justifications j
        JOIN students s   ON s.id = j.student_id
        LEFT JOIN attendance a ON a.id = j.attendance_id
        WHERE a.session_id = %s
        ORDER BY j.created_at DESC
        """,
        (session_id,),
    )
    rows = cur.fetchall()
    cur.close()
    return [_row_admin(r) for r in rows]


def get_by_attendance(attendance_id: int) -> dict | None:
    """Check if a justification already exists for this attendance record."""
    cursor.execute(
        "SELECT id FROM justifications WHERE attendance_id = %s", (attendance_id,)
    )
    row = cursor.fetchone()
    return {"id": row[0]} if row else None


def get_by_id(justification_id: int) -> dict | None:
    cursor.execute(
        """
        SELECT j.id, j.student_id, j.attendance_id, j.reason, j.file_path,
               j.status, j.reviewed_at, j.created_at,
               s.first_name, s.last_name, a.date, a.time,
               j.reviewer_comment
        FROM justifications j
        JOIN students s   ON s.id = j.student_id
        LEFT JOIN attendance a ON a.id = j.attendance_id
        WHERE j.id = %s
        """,
        (justification_id,),
    )
    row = cursor.fetchone()
    return _row_admin(row) if row else None


# ── update status ─────────────────────────────────────────────────────────────

def update_status(justification_id: int, status: str,
                  reviewer_id: int, reviewer_type: str,
                  reviewer_comment: str | None = None) -> dict | None:
    cursor.execute(
        """
        UPDATE justifications
        SET status = %s, reviewer_id = %s, reviewer_type = %s,
            reviewer_comment = %s, reviewed_at = CURRENT_TIMESTAMP
        WHERE id = %s
        RETURNING id
        """,
        (status, reviewer_id, reviewer_type, reviewer_comment, justification_id),
    )
    if not cursor.fetchone():
        return None

    # If approved: update the attendance record to 'Justified'
    if status == "approved":
        cursor.execute(
            """
            UPDATE attendance SET status = 'Justified'
            WHERE id = (SELECT attendance_id FROM justifications WHERE id = %s)
            """,
            (justification_id,),
        )

    return get_by_id(justification_id)


def delete(justification_id: int) -> bool:
    cursor.execute(
        "SELECT file_path FROM justifications WHERE id = %s",
        (justification_id,),
    )
    row = cursor.fetchone()
    if not row:
        return False
    if row[0]:
        delete_file("justification_files", row[0])
    cursor.execute("DELETE FROM justifications WHERE id = %s", (justification_id,))
    return True


# ── private helpers ───────────────────────────────────────────────────────────

def _row(r) -> dict:
    return {
        "id":            r[0],
        "student_id":    r[1],
        "attendance_id": r[2],
        "reason":        r[3],
        "file_path":     r[4],
        "status":        r[5],
        "reviewed_at":   str(r[6]) if r[6] else None,
        "created_at":    str(r[7]),
    }


def _row_full(r) -> dict:
    d = _row(r)
    d["absence_date"] = str(r[8]) if r[8] else None
    d["absence_time"] = str(r[9]) if r[9] else None
    return d


def _row_admin(r) -> dict:
    return {
        "id":               r[0],
        "student_id":       r[1],
        "attendance_id":    r[2],
        "reason":           r[3],
        "file_path":        r[4],
        "status":           r[5],
        "reviewed_at":      str(r[6]) if r[6] else None,
        "created_at":       str(r[7]),
        "student_name":     f"{r[8]} {r[9]}",
        "absence_date":     str(r[10]) if r[10] else None,
        "absence_time":     str(r[11]) if r[11] else None,
        "reviewer_comment": r[12] if len(r) > 12 else None,
    }

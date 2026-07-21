from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from database import cursor, conn

router = APIRouter()


from typing import Optional

class Student(BaseModel):
    first_name: str
    last_name: str
    email: str
    password: str
    category: str
    class_id: Optional[int] = None


@router.get("/students")
def get_students():
    cur = conn.cursor()
    cur.execute(
        """
        SELECT s.id, s.first_name, s.last_name, s.email, s.category,
               s.class_id, c.name AS class_name
        FROM students s
        LEFT JOIN classes c ON c.id = s.class_id
        ORDER BY s.last_name, s.first_name
        """
    )
    rows = cur.fetchall()
    cur.close()

    result = []
    for s in rows:
        result.append({
            "id":         s[0],
            "fullname":   f"{s[1]} {s[2]}",
            "first_name": s[1],
            "last_name":  s[2],
            "email":      s[3],
            "category":   s[4],
            "class_id":   s[5],
            "class_name": s[6] or None,
        })

    return {"students": result}


@router.get("/students/{student_id}/summary")
def student_summary(student_id: int):
    cur = conn.cursor()
    # Basic info
    cur.execute(
        """
        SELECT s.id, s.first_name, s.last_name, s.email, s.category,
               c.name AS class_name, s.class_id
        FROM students s
        LEFT JOIN classes c ON c.id = s.class_id
        WHERE s.id = %s
        """,
        (student_id,),
    )
    row = cur.fetchone()
    if not row:
        cur.close()
        raise HTTPException(status_code=404, detail="Student not found")

    # Attendance counts — DB stores 'Present', 'Absent', 'Retard'; legacy may have 'Late'
    cur.execute(
        """
        SELECT
            COUNT(*) FILTER (WHERE status = 'Present')              AS present,
            COUNT(*) FILTER (WHERE status IN ('Retard', 'Late'))    AS late,
            COUNT(*) FILTER (WHERE status = 'Absent')               AS absent,
            COUNT(*)                                                 AS total
        FROM attendance
        WHERE student_id = %s
        """,
        (student_id,),
    )
    stats = cur.fetchone()

    # Recent attendance records (last 10) — attendance table has no session link
    cur.execute(
        """
        SELECT a.date, a.time, a.status
        FROM attendance a
        WHERE a.student_id = %s
        ORDER BY a.date DESC, a.time DESC
        LIMIT 10
        """,
        (student_id,),
    )
    recent = cur.fetchall()
    cur.close()

    present = stats[0] or 0
    late    = stats[1] or 0
    absent  = stats[2] or 0
    total   = stats[3] or 0
    rate    = round((present + late) / total * 100, 1) if total else 0.0

    return {
        "student": {
            "id":         row[0],
            "fullname":   f"{row[1]} {row[2]}",
            "email":      row[3],
            "category":   row[4],
            "class_name": row[5],
            "class_id":   row[6],
        },
        "stats": {
            "present": present,
            "late":    late,
            "absent":  absent,
            "total":   total,
            "rate":    rate,
        },
        "recent": [
            {
                "date":   str(r[0]),
                "time":   str(r[1])[:5] if r[1] else "—",
                "status": r[2],
            }
            for r in recent
        ],
    }


@router.post("/students")
def add_student(student: Student):
    cursor.execute(
        """
        INSERT INTO students
        (first_name, last_name, email, password, category, class_id)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            student.first_name,
            student.last_name,
            student.email,
            student.password,
            student.category,
            student.class_id,
        )
    )

    conn.commit()

    return {"message": "Student added"}


@router.get("/students/{student_id}/attendance-records")
def student_attendance_records(student_id: int):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT a.id, a.date, a.time, a.status,
               j.id         AS just_id,
               j.status     AS just_status,
               j.reason     AS just_reason,
               su.name      AS subject_name,
               CONCAT(p.first_name,' ',p.last_name) AS prof_name,
               si.start_time AS sess_start,
               si.end_time   AS sess_end,
               si.session_type
        FROM attendance a
        LEFT JOIN justifications    j  ON j.attendance_id  = a.id
        LEFT JOIN session_instances si ON si.id            = a.session_id
        LEFT JOIN subjects          su ON su.id            = si.subject_id
        LEFT JOIN professors        p  ON p.id             = si.professor_id
        WHERE a.student_id = %s
        ORDER BY a.date DESC, a.time DESC
        """,
        (student_id,),
    )
    rows = cur.fetchall()
    cur.close()
    return {
        "records": [
            {
                "id":                   r[0],
                "date":                 str(r[1]),
                "time":                 str(r[2])[:5] if r[2] else "—",
                "status":               r[3],
                "justification_id":     r[4],
                "justification_status": r[5],
                "justification_reason": r[6],
                "subject_name":         r[7],
                "professor_name":       r[8],
                "session_start":        str(r[9])[:5] if r[9] else None,
                "session_end":          str(r[10])[:5] if r[10] else None,
                "session_type":         r[11],
            }
            for r in rows
        ]
    }


@router.get("/students/{student_id}/session-stats")
def student_session_stats(student_id: int):
    """Per-session attendance for a student — counts virtual absences for unscanned sessions."""
    # Ensure all expired sessions are closed and absent records exist before querying.
    try:
        from sessions.service import close_expired_sessions
        close_expired_sessions()
    except Exception:
        pass
    cur = conn.cursor()
    cur.execute("SELECT class_id FROM students WHERE id = %s", (student_id,))
    row = cur.fetchone()
    if not row or not row[0]:
        cur.close()
        return {"stats": {"total": 0, "present": 0, "late": 0, "absent": 0, "rate": 0.0}, "sessions": []}
    class_id = row[0]

    cur.execute(
        """
        SELECT si.id, si.session_date, si.start_time, si.end_time,
               su.name AS subject_name,
               CONCAT(p.first_name, ' ', p.last_name) AS prof_name,
               si.session_type
        FROM session_instances si
        LEFT JOIN subjects  su ON su.id = si.subject_id
        LEFT JOIN professors p  ON p.id  = si.professor_id
        WHERE si.class_id = %s
          AND (
               si.session_date < CURRENT_DATE
            OR (si.session_date = CURRENT_DATE AND si.end_time <= CURRENT_TIME)
          )
        ORDER BY si.session_date DESC, si.start_time DESC
        """,
        (class_id,),
    )
    session_rows = cur.fetchall()

    if not session_rows:
        cur.close()
        return {"stats": {"total": 0, "present": 0, "late": 0, "absent": 0, "rate": 0.0}, "sessions": []}

    session_ids = [r[0] for r in session_rows]
    placeholders = ",".join(["%s"] * len(session_ids))
    cur.execute(
        f"""
        SELECT a.id, a.session_id, a.status, a.time,
               j.id AS just_id, j.status AS just_status, j.reason AS just_reason
        FROM attendance a
        LEFT JOIN justifications j ON j.attendance_id = a.id
        WHERE a.student_id = %s AND a.session_id IN ({placeholders})
        """,
        [student_id] + session_ids,
    )
    att_by_session = {}
    for r in cur.fetchall():
        att_by_session[r[1]] = {
            "att_id": r[0],
            "status": r[2],
            "time": str(r[3])[:5] if r[3] else None,
            "justification_id": r[4],
            "justification_status": r[5],
            "justification_reason": r[6],
        }
    cur.close()

    total = present = late = absent = 0
    sessions = []
    for sr in session_rows:
        total += 1
        sid = sr[0]
        att = att_by_session.get(sid)
        if att:
            st = att["status"].lower()
            if st == "present":
                present += 1; status_key = "present"
            elif st in ("retard", "late"):
                late += 1; status_key = "retard"
            else:
                absent += 1; status_key = "absent"
        else:
            absent += 1; status_key = "absent"; att = None

        sessions.append({
            "session_id":           sid,
            "date":                 str(sr[1]),
            "start_time":           str(sr[2])[:5] if sr[2] else None,
            "end_time":             str(sr[3])[:5] if sr[3] else None,
            "subject_name":         sr[4] or "—",
            "professor_name":       sr[5] or "—",
            "session_type":         sr[6] or "regular",
            "status":               status_key,
            "att_id":               att["att_id"]             if att else None,
            "scan_time":            att["time"]               if att else None,
            "justification_id":     att["justification_id"]   if att else None,
            "justification_status": att["justification_status"] if att else None,
        })

    rate = round((present + late) / total * 100, 1) if total else 0.0
    return {
        "stats":    {"total": total, "present": present, "late": late, "absent": absent, "rate": rate},
        "sessions": sessions,
    }


@router.delete("/students/{student_id}")
def delete_student(student_id: int):
    cursor.execute("DELETE FROM students WHERE id = %s RETURNING id", (student_id,))
    if not cursor.fetchone():
        raise HTTPException(status_code=404, detail="Student not found")
    return {"message": "Student deleted"}

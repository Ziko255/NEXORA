from database import cursor


# ── global ────────────────────────────────────────────────────────────────────

def global_overview() -> dict:
    cursor.execute("SELECT COUNT(*) FROM students")
    total_students = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM professors")
    total_professors = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM attendance")
    total_records = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(*) FROM attendance WHERE status='Present'"
    )
    total_presents = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(*) FROM attendance WHERE date=CURRENT_DATE"
    )
    today_records = cursor.fetchone()[0]

    global_rate = round(total_presents / total_records * 100, 1) if total_records else 0.0

    return {
        "total_students":    total_students,
        "total_professors":  total_professors,
        "total_records":     total_records,
        "total_presents":    total_presents,
        "global_attendance_rate": global_rate,
        "today_records":     today_records,
    }


# ── per-class ─────────────────────────────────────────────────────────────────

def class_analytics(class_name: str) -> dict:
    cursor.execute("SELECT id, name, department, year FROM classes WHERE name=%s", (class_name.upper(),))
    cls = cursor.fetchone()
    if not cls:
        return {}

    class_id = cls[0]

    cursor.execute(
        "SELECT COUNT(*) FROM students WHERE class_id=%s", (class_id,)
    )
    student_count = cursor.fetchone()[0]

    cursor.execute(
        """
        SELECT
            COUNT(*) FILTER (WHERE a.status='Present') AS presents,
            COUNT(*) FILTER (WHERE a.status='Absent')  AS absences,
            COUNT(*) FILTER (WHERE a.status='Retard')  AS lates,
            COUNT(*)                                   AS total
        FROM attendance a
        JOIN students s ON s.id = a.student_id
        WHERE s.class_id = %s
        """,
        (class_id,),
    )
    row = cursor.fetchone()
    presents, absences, lates, total = row

    rate = round(presents / total * 100, 1) if total else 0.0

    monthly = _monthly_for_class(class_id)
    at_risk = _at_risk_students(class_id)

    return {
        "class":         {"id": cls[0], "name": cls[1], "department": cls[2], "year": cls[3]},
        "student_count": student_count,
        "totals":        {"presents": presents, "absences": absences, "lates": lates, "total": total},
        "attendance_rate": rate,
        "monthly_trend": monthly,
        "at_risk_count": len(at_risk),
        "at_risk":       at_risk,
    }


def _monthly_for_class(class_id: int) -> list[dict]:
    cursor.execute(
        """
        SELECT
            TO_CHAR(a.date,'YYYY-MM') AS month,
            COUNT(*) FILTER (WHERE a.status='Present') AS presents,
            COUNT(*)                                   AS total
        FROM attendance a
        JOIN students s ON s.id = a.student_id
        WHERE s.class_id = %s
        GROUP BY month
        ORDER BY month DESC LIMIT 12
        """,
        (class_id,),
    )
    return [
        {"month": r[0], "presents": r[1], "total": r[2],
         "rate": round(r[1]/r[2]*100, 1) if r[2] else 0.0}
        for r in cursor.fetchall()
    ]


def _at_risk_students(class_id: int) -> list[dict]:
    """Return students whose absence rate > 20 %."""
    cursor.execute(
        """
        SELECT
            s.id, s.first_name, s.last_name,
            COUNT(*) FILTER (WHERE a.status='Present') AS presents,
            COUNT(*) FILTER (WHERE a.status='Absent')  AS absences,
            COUNT(*)                                   AS total
        FROM students s
        LEFT JOIN attendance a ON a.student_id = s.id
        WHERE s.class_id = %s
        GROUP BY s.id
        HAVING COUNT(*) > 0
          AND (COUNT(*) FILTER (WHERE a.status='Absent'))::float / COUNT(*) > 0.20
        ORDER BY absences DESC
        """,
        (class_id,),
    )
    return [
        {
            "student_id":   r[0],
            "name":         f"{r[1]} {r[2]}",
            "presents":     r[3],
            "absences":     r[4],
            "total":        r[5],
            "absence_rate": round(r[4]/r[5]*100, 1),
        }
        for r in cursor.fetchall()
    ]


# ── per-department ────────────────────────────────────────────────────────────

def department_analytics(department: str) -> dict:
    dept = department.upper()
    cursor.execute(
        """
        SELECT
            COUNT(DISTINCT s.id) AS students,
            COUNT(*) FILTER (WHERE a.status='Present') AS presents,
            COUNT(*) FILTER (WHERE a.status='Absent')  AS absences,
            COUNT(*)                                   AS total
        FROM students s
        LEFT JOIN attendance a ON a.student_id = s.id
        WHERE s.category = %s
        """,
        (dept,),
    )
    row = cursor.fetchone()
    rate = round(row[1] / row[3] * 100, 1) if row[3] else 0.0

    # Break down by class
    classes = []
    for cls_name in ([f"{dept}1", f"{dept}2"]):
        data = class_analytics(cls_name)
        if data:
            classes.append(data)

    return {
        "department":      dept,
        "total_students":  row[0],
        "presents":        row[1],
        "absences":        row[2],
        "total":           row[3],
        "attendance_rate": rate,
        "classes":         classes,
    }


# ── per-professor ─────────────────────────────────────────────────────────────

def professor_analytics(professor_id: int) -> dict:
    cursor.execute(
        "SELECT id, first_name, last_name, department, specialty FROM professors WHERE id=%s",
        (professor_id,),
    )
    prof = cursor.fetchone()
    if not prof:
        return {}

    cursor.execute(
        """
        SELECT c.name
        FROM professor_classes pc
        JOIN classes c ON c.id = pc.class_id
        WHERE pc.professor_id = %s
        """,
        (professor_id,),
    )
    class_names = [r[0] for r in cursor.fetchall()]

    classes = [class_analytics(n) for n in class_names]

    return {
        "professor": {
            "id": prof[0], "name": f"{prof[1]} {prof[2]}",
            "department": prof[3], "specialty": prof[4],
        },
        "assigned_classes": class_names,
        "class_analytics":  classes,
    }


# ── attendance trends ─────────────────────────────────────────────────────────

def attendance_trends(class_name: str, days: int = 30) -> list[dict]:
    cursor.execute(
        """
        SELECT a.date,
               COUNT(*) FILTER (WHERE a.status='Present') AS presents,
               COUNT(*)                                   AS total
        FROM attendance a
        JOIN students s ON s.id = a.student_id
        JOIN classes c  ON c.id = s.class_id
        WHERE c.name = %s
          AND a.date >= CURRENT_DATE - INTERVAL '%s days'
        GROUP BY a.date
        ORDER BY a.date
        """,
        (class_name.upper(), days),
    )
    return [
        {"date": str(r[0]), "presents": r[1], "total": r[2],
         "rate": round(r[1]/r[2]*100, 1) if r[2] else 0.0}
        for r in cursor.fetchall()
    ]


# ── top/bottom performers ─────────────────────────────────────────────────────

def admin_dashboard() -> dict:
    """
    Single endpoint for the admin dashboard:
    global KPIs, per-class today summary, active sessions, top absent students.
    Uses per-request cursors to stay safe under concurrent load.
    """
    from database import conn as _conn
    cur = _conn.cursor()

    # ── Global KPIs ───────────────────────────────────────────
    cur.execute("SELECT COUNT(*) FROM students")
    total_students = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM professors")
    total_professors = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM classes")
    total_classes = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM attendance WHERE date = CURRENT_DATE")
    today_scans = cur.fetchone()[0]

    cur.execute(
        "SELECT COUNT(*) FROM attendance WHERE date = CURRENT_DATE AND status = 'Present'"
    )
    today_present = cur.fetchone()[0]

    cur.execute(
        "SELECT COUNT(*) FROM attendance WHERE date = CURRENT_DATE AND status = 'Retard'"
    )
    today_late = cur.fetchone()[0]

    # Active sessions right now (includes auto-detection by time regardless of DB status)
    cur.execute("""
        SELECT COUNT(*) FROM session_instances
        WHERE session_date = CURRENT_DATE
          AND start_time   <= CURRENT_TIME
          AND end_time     >  CURRENT_TIME
          AND status NOT IN ('closed')
    """)
    active_sessions = cur.fetchone()[0]

    # Absent today = explicit Absent records (from closed sessions)
    #             + virtual absents (in started sessions, no scan yet)
    cur.execute("""
        SELECT
          (SELECT COUNT(*) FROM attendance
           WHERE date = CURRENT_DATE AND status = 'Absent')
          +
          (SELECT COUNT(DISTINCT s.id)
           FROM students s
           JOIN session_instances si ON si.class_id = s.class_id
           WHERE si.session_date = CURRENT_DATE
             AND si.start_time  <= CURRENT_TIME
             AND si.status      != 'closed'
             AND s.id NOT IN (
                 SELECT student_id FROM attendance WHERE date = CURRENT_DATE
             ))
        AS today_absent
    """)
    today_absent = cur.fetchone()[0] or 0

    # Overall attendance rate (all time) — Present + Retard + Late counts as "attended"
    cur.execute("SELECT COUNT(*) FROM attendance WHERE status != 'Absent'")
    total_attended = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM attendance WHERE status = 'Absent'")
    total_absent_all = cur.fetchone()[0]
    total_records = total_attended + total_absent_all
    global_rate = round(total_attended / total_records * 100, 1) if total_records else 0.0

    # ── Per-class today summary ───────────────────────────────
    cur.execute("""
        SELECT c.id, c.name, c.department,
               COUNT(DISTINCT s.id) AS total_students,
               COUNT(DISTINCT a.student_id)
                   FILTER (WHERE a.date = CURRENT_DATE AND a.status = 'Present') AS today_present,
               COUNT(DISTINCT a.student_id)
                   FILTER (WHERE a.date = CURRENT_DATE AND a.status = 'Retard')  AS today_late,
               COUNT(DISTINCT a.student_id)
                   FILTER (WHERE a.date = CURRENT_DATE AND a.status = 'Absent')  AS today_absent_explicit
        FROM classes c
        LEFT JOIN students   s ON s.class_id = c.id
        LEFT JOIN attendance a ON a.student_id = s.id
        GROUP BY c.id, c.name, c.department
        ORDER BY c.name
    """)
    raw_classes = cur.fetchall()

    # Virtual absents per class: students in started sessions today with no scan
    cur.execute("""
        SELECT si.class_id, COUNT(DISTINCT s.id)
        FROM students s
        JOIN session_instances si ON si.class_id = s.class_id
        WHERE si.session_date = CURRENT_DATE
          AND si.start_time  <= CURRENT_TIME
          AND si.status      != 'closed'
          AND s.id NOT IN (
              SELECT student_id FROM attendance WHERE date = CURRENT_DATE
          )
        GROUP BY si.class_id
    """)
    virtual_absent_map = {r[0]: r[1] for r in cur.fetchall()}

    classes = [
        {
            "class_id":       r[0],
            "class_name":     r[1],
            "department":     r[2],
            "total_students": r[3],
            "today_present":  r[4] or 0,
            "today_late":     r[5] or 0,
            "today_absent":   (r[6] or 0) + virtual_absent_map.get(r[0], 0),
        }
        for r in raw_classes
    ]

    # ── Top absent students (last 30 days) ────────────────────
    cur.execute("""
        SELECT s.id,
               s.first_name || ' ' || s.last_name AS fullname,
               c.name AS class_name,
               COUNT(*) FILTER (WHERE a.status = 'Absent') AS absences
        FROM students s
        LEFT JOIN attendance a ON a.student_id = s.id
                              AND a.date >= CURRENT_DATE - INTERVAL '30 days'
        LEFT JOIN classes c ON c.id = s.class_id
        GROUP BY s.id, fullname, c.name
        HAVING COUNT(*) FILTER (WHERE a.status = 'Absent') > 0
        ORDER BY absences DESC
        LIMIT 10
    """)
    top_absent = [
        {"student_id": r[0], "fullname": r[1], "class_name": r[2], "absences": r[3]}
        for r in cur.fetchall()
    ]

    # ── Today's active session list ───────────────────────────
    cur.execute("""
        SELECT si.id, s.name AS subject_name, c.name AS class_name,
               si.start_time, si.end_time, si.status,
               CONCAT(p.first_name, ' ', p.last_name) AS professor_name
        FROM session_instances si
        JOIN subjects    s ON s.id = si.subject_id
        JOIN classes     c ON c.id = si.class_id
        LEFT JOIN professors p ON p.id = si.professor_id
        WHERE si.session_date = CURRENT_DATE
        ORDER BY si.start_time
    """)
    from sessions.service import _compute_effective_status
    from datetime import date as _today_date
    _today = _today_date.today()
    today_sessions = [
        {
            "session_id":     r[0],
            "subject_name":   r[1],
            "class_name":     r[2],
            "start_time":     str(r[3])[:5],
            "end_time":       str(r[4])[:5],
            "status":         _compute_effective_status(r[5], _today, r[3], r[4]),
            "professor_name": r[6],
        }
        for r in cur.fetchall()
    ]

    cur.close()

    return {
        "total_students":    total_students,
        "total_professors":  total_professors,
        "total_classes":     total_classes,
        "today_scans":       today_scans,
        "today_present":     today_present,
        "today_late":        today_late,
        "today_absent":      today_absent,
        "active_sessions":   active_sessions,
        "global_rate":       global_rate,
        "classes":           classes,
        "top_absent":        top_absent,
        "today_sessions":    today_sessions,
    }


def top_students(class_name: str | None = None, limit: int = 10) -> list[dict]:
    where = "WHERE s.class_id = (SELECT id FROM classes WHERE name=%s)" if class_name else "WHERE 1=1"
    params = [class_name.upper()] if class_name else []
    params.append(limit)
    cursor.execute(
        f"""
        SELECT s.id, s.first_name, s.last_name,
               COUNT(*) FILTER (WHERE a.status='Present') AS presents,
               COUNT(*) AS total
        FROM students s
        LEFT JOIN attendance a ON a.student_id = s.id
        {where}
        GROUP BY s.id
        HAVING COUNT(*) > 0
        ORDER BY (COUNT(*) FILTER (WHERE a.status='Present'))::float / COUNT(*) DESC
        LIMIT %s
        """,
        params,
    )
    return [
        {
            "student_id": r[0],
            "name":       f"{r[1]} {r[2]}",
            "presents":   r[3],
            "total":      r[4],
            "rate":       round(r[3]/r[4]*100, 1),
        }
        for r in cursor.fetchall()
    ]

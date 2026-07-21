from database import cursor, conn
from datetime import date as date_type, datetime, timedelta, time as time_type
from typing import Optional

DAY_NAMES = {1: "Lundi", 2: "Mardi", 3: "Mercredi", 4: "Jeudi", 5: "Vendredi"}

# ─────────────────────────────────────────────────────────────
# SUBJECTS
# ─────────────────────────────────────────────────────────────

def list_subjects(department: str = None, class_id: int = None, professor_id: int = None) -> list:
    q = """
        SELECT s.id, s.name, COALESCE(s.code,''), COALESCE(s.department,''),
               COALESCE(s.credits,3),
               p.id, CONCAT(p.first_name,' ',p.last_name),
               c.id, c.name
        FROM subjects s
        LEFT JOIN professors p ON s.professor_id = p.id
        LEFT JOIN classes    c ON s.class_id     = c.id
        WHERE 1=1
    """
    params = []
    if professor_id:
        q += " AND s.professor_id = %s"
        params.append(professor_id)
    if department:
        q += " AND (s.department = %s OR p.department = %s)"
        params += [department, department]
    if class_id:
        q += " AND s.class_id = %s"
        params.append(class_id)
    q += " ORDER BY s.name"
    cur = conn.cursor()
    cur.execute(q, params)
    rows = cur.fetchall()
    cur.close()
    cols = ["id","name","code","department","credits",
            "professor_id","professor_name","class_id","class_name"]
    return [dict(zip(cols, r)) for r in rows]


def get_subject(sid: int) -> Optional[dict]:
    cursor.execute("""
        SELECT s.id, s.name, COALESCE(s.code,''), COALESCE(s.department,''),
               COALESCE(s.credits,3),
               p.id, CONCAT(p.first_name,' ',p.last_name),
               c.id, c.name
        FROM subjects s
        LEFT JOIN professors p ON s.professor_id = p.id
        LEFT JOIN classes    c ON s.class_id     = c.id
        WHERE s.id = %s
    """, (sid,))
    row = cursor.fetchone()
    if not row:
        return None
    cols = ["id","name","code","department","credits",
            "professor_id","professor_name","class_id","class_name"]
    return dict(zip(cols, row))


def create_subject(data: dict) -> dict:
    cursor.execute("""
        INSERT INTO subjects (name, code, department, credits, professor_id, class_id)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id
    """, (data["name"], data.get("code"), data.get("department"),
          data.get("credits", 3), data.get("professor_id"), data.get("class_id")))
    return get_subject(cursor.fetchone()[0])


def update_subject(sid: int, data: dict) -> Optional[dict]:
    fields, values = [], []
    for f in ["name","code","department","credits","professor_id","class_id"]:
        if f in data:
            fields.append(f"{f} = %s")
            values.append(data[f])
    if not fields:
        return get_subject(sid)
    values.append(sid)
    cursor.execute(f"UPDATE subjects SET {', '.join(fields)} WHERE id = %s", values)

    # Keep schedule_slots in sync when the responsible professor changes
    if "professor_id" in data:
        cursor.execute(
            "UPDATE schedule_slots SET professor_id = %s WHERE subject_id = %s",
            (data["professor_id"], sid)
        )

    return get_subject(sid)


def delete_subject(sid: int) -> bool:
    cursor.execute("DELETE FROM subjects WHERE id = %s RETURNING id", (sid,))
    return bool(cursor.fetchone())


# ─────────────────────────────────────────────────────────────
# SCHEDULE SLOTS
# ─────────────────────────────────────────────────────────────

_SLOT_SELECT = """
    SELECT ss.id, ss.day_of_week, ss.start_time, ss.end_time, ss.room, ss.is_active,
           s.id, s.name, COALESCE(s.code,''),
           p.id, CONCAT(p.first_name,' ',p.last_name),
           c.id, c.name
    FROM schedule_slots ss
    JOIN subjects    s ON ss.subject_id   = s.id
    LEFT JOIN professors p ON ss.professor_id = p.id
    JOIN classes     c ON ss.class_id     = c.id
"""

def _slot_row(row: tuple) -> dict:
    cols = ["id","day_of_week","start_time","end_time","room","is_active",
            "subject_id","subject_name","subject_code",
            "professor_id","professor_name","class_id","class_name"]
    d = dict(zip(cols, row))
    d["start_time"] = str(d["start_time"])[:5]
    d["end_time"]   = str(d["end_time"])[:5]
    d["day_name"]   = DAY_NAMES.get(d["day_of_week"], "")
    return d


def list_slots(class_id: int = None, professor_id: int = None,
               day_of_week: int = None) -> list:
    q = _SLOT_SELECT + " WHERE 1=1"
    params = []
    if class_id:
        q += " AND ss.class_id = %s";     params.append(class_id)
    if professor_id:
        q += " AND ss.professor_id = %s"; params.append(professor_id)
    if day_of_week:
        q += " AND ss.day_of_week = %s";  params.append(day_of_week)
    q += " ORDER BY ss.class_id, ss.day_of_week, ss.start_time"
    cursor.execute(q, params)
    return [_slot_row(r) for r in cursor.fetchall()]


def get_slot(slot_id: int) -> Optional[dict]:
    cursor.execute(_SLOT_SELECT + " WHERE ss.id = %s", (slot_id,))
    row = cursor.fetchone()
    return _slot_row(row) if row else None


def check_slot_conflict(class_id: int, day_of_week: int, start_time: str,
                         end_time: str, exclude_id: int = None) -> bool:
    q = """
        SELECT id FROM schedule_slots
        WHERE class_id = %s AND day_of_week = %s AND is_active = TRUE
          AND (
               (start_time  < %s::TIME AND end_time > %s::TIME)
            OR (start_time >= %s::TIME AND start_time < %s::TIME)
          )
    """
    params = [class_id, day_of_week, end_time, start_time, start_time, end_time]
    if exclude_id:
        q += " AND id != %s"
        params.append(exclude_id)
    cursor.execute(q, params)
    return bool(cursor.fetchone())


def create_slot(data: dict) -> dict:
    cursor.execute("""
        INSERT INTO schedule_slots
            (subject_id, professor_id, class_id, day_of_week, start_time, end_time, room, is_active)
        VALUES (%s, %s, %s, %s, %s, %s, %s, TRUE)
        RETURNING id
    """, (data["subject_id"], data.get("professor_id"), data["class_id"],
          data["day_of_week"], data["start_time"], data["end_time"], data.get("room")))
    return get_slot(cursor.fetchone()[0])


def update_slot(slot_id: int, data: dict) -> Optional[dict]:
    fields, values = [], []
    for f in ["subject_id","professor_id","class_id","day_of_week",
              "start_time","end_time","room","is_active"]:
        if f in data:
            fields.append(f"{f} = %s")
            values.append(data[f])
    if not fields:
        return get_slot(slot_id)
    values.append(slot_id)
    cursor.execute(f"UPDATE schedule_slots SET {', '.join(fields)} WHERE id = %s", values)
    return get_slot(slot_id)


def delete_slot(slot_id: int) -> bool:
    cursor.execute("DELETE FROM schedule_slots WHERE id = %s RETURNING id", (slot_id,))
    return bool(cursor.fetchone())


# ─────────────────────────────────────────────────────────────
# SESSION INSTANCES
# ─────────────────────────────────────────────────────────────

_SI_SELECT = """
    SELECT si.id, si.slot_id, si.session_date, si.start_time, si.end_time,
           si.session_type, si.status, si.late_threshold_minutes, si.notes,
           s.id, s.name, COALESCE(s.code,''),
           p.id, CONCAT(p.first_name,' ',p.last_name),
           c.id, c.name,
           si.cancellation_reason
    FROM session_instances si
    JOIN subjects    s ON si.subject_id   = s.id
    LEFT JOIN professors p ON si.professor_id = p.id
    JOIN classes     c ON si.class_id     = c.id
"""


def _compute_effective_status(db_status: str, sess_date, start_t, end_t) -> str:
    """Return real-time display status based on DB status and current clock."""
    if db_status == "cancelled":
        return "cancelled"
    if db_status == "closed":
        return "closed"

    now      = datetime.now()
    today    = now.date()
    now_time = now.time()

    # Normalise sess_date to a date object
    if isinstance(sess_date, str):
        sess_date = date_type.fromisoformat(sess_date)

    # Normalise time values — psycopg2 returns TIME as datetime.time,
    # but defensive handling for timedelta (interval) columns.
    def _to_time(t):
        if isinstance(t, time_type):
            return t
        if isinstance(t, timedelta):
            s = int(t.total_seconds())
            return time_type(s // 3600, (s % 3600) // 60)
        # string fallback
        parts = str(t)[:5].split(":")
        return time_type(int(parts[0]), int(parts[1]))

    start_t = _to_time(start_t)
    end_t   = _to_time(end_t)

    # Past date or time already passed
    if sess_date < today or (sess_date == today and end_t <= now_time):
        return "closed"
    # Currently running
    if sess_date == today and start_t <= now_time:
        return "active"
    # Future
    return "scheduled"


def _si_row(row: tuple) -> dict:
    cols = ["id","slot_id","session_date","start_time","end_time",
            "session_type","status","late_threshold_minutes","notes",
            "subject_id","subject_name","subject_code",
            "professor_id","professor_name","class_id","class_name",
            "cancellation_reason"]
    d = dict(zip(cols, row))

    # Compute effective status BEFORE converting to strings
    d["status"] = _compute_effective_status(
        d["status"], d["session_date"], d["start_time"], d["end_time"]
    )

    d["session_date"] = str(d["session_date"])
    d["start_time"]   = str(d["start_time"])[:5]
    d["end_time"]     = str(d["end_time"])[:5]
    return d


def list_instances(class_id: int = None, professor_id: int = None,
                   subject_id: int = None, date_from: str = None,
                   date_to: str = None, status: str = None,
                   session_type: str = None) -> list:
    # Auto-generate missing instances for the requested date window
    try:
        if date_from and date_to:
            _ensure_instances_for_range(date_from, date_to)
        elif date_from:
            _ensure_instances_for_range(date_from, date_type.today())
        elif date_to:
            _ensure_instances_for_range(date_type.today(), date_to)
    except Exception as e:
        print(f"[list_instances] _ensure_instances_for_range error: {e}")

    q = _SI_SELECT + " WHERE 1=1"
    params = []
    if class_id:     q += " AND si.class_id = %s";      params.append(class_id)
    if professor_id:
        q += """ AND (si.professor_id = %s
                  OR (si.professor_id IS NULL AND si.subject_id IN (
                      SELECT id FROM subjects WHERE professor_id = %s
                  )))"""
        params += [professor_id, professor_id]
    if subject_id:   q += " AND si.subject_id = %s";    params.append(subject_id)
    if date_from:     q += " AND si.session_date >= %s";  params.append(date_from)
    if date_to:       q += " AND si.session_date <= %s";  params.append(date_to)
    if session_type:  q += " AND si.session_type = %s";   params.append(session_type)
    # NOTE: status is NOT filtered in SQL — effective status is computed from time,
    # so we filter in Python after _si_row() computes the real-time status.
    q += " ORDER BY si.session_date DESC, si.start_time"
    cur = conn.cursor()
    cur.execute(q, params)
    rows = cur.fetchall()
    cur.close()
    result = [_si_row(r) for r in rows]
    if status:
        result = [r for r in result if r["status"] == status]
    return result


def get_instance(sid: int) -> Optional[dict]:
    cursor.execute(_SI_SELECT + " WHERE si.id = %s", (sid,))
    row = cursor.fetchone()
    return _si_row(row) if row else None


def create_instance(data: dict) -> dict:
    cursor.execute("""
        INSERT INTO session_instances
            (slot_id, subject_id, professor_id, class_id,
             session_date, start_time, end_time,
             session_type, status, late_threshold_minutes, notes)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        RETURNING id
    """, (
        data.get("slot_id"), data["subject_id"], data.get("professor_id"),
        data["class_id"], data["session_date"],
        data["start_time"], data["end_time"],
        data.get("session_type","regular"), data.get("status","scheduled"),
        data.get("late_threshold_minutes", 10), data.get("notes"),
    ))
    return get_instance(cursor.fetchone()[0])


def update_instance(sid: int, data: dict) -> Optional[dict]:
    fields, values = [], []
    for f in ["status","notes","late_threshold_minutes","session_type",
              "start_time","end_time","session_date"]:
        if f in data:
            fields.append(f"{f} = %s")
            values.append(data[f])
    if not fields:
        return get_instance(sid)
    values.append(sid)
    cursor.execute(f"UPDATE session_instances SET {', '.join(fields)} WHERE id = %s", values)
    return get_instance(sid)


def delete_instance(sid: int) -> bool:
    """Delete a session with cascading cleanup of justifications and attendance records."""
    cur = conn.cursor()
    try:
        # 1. Remove justifications linked to this session's attendance records
        cur.execute("""
            DELETE FROM justifications
            WHERE attendance_id IN (
                SELECT id FROM attendance WHERE session_id = %s
            )
        """, (sid,))

        # 2. Remove all attendance records for this session
        cur.execute("DELETE FROM attendance WHERE session_id = %s", (sid,))

        # 3. Delete the session instance itself
        cur.execute(
            "DELETE FROM session_instances WHERE id = %s RETURNING id", (sid,)
        )
        row = cur.fetchone()
        cur.close()
        return bool(row)
    except Exception:
        cur.close()
        raise


def get_current_session(class_id: int = None, professor_id: int = None) -> Optional[dict]:
    q = _SI_SELECT + """
        WHERE si.session_date = CURRENT_DATE
          AND si.start_time <= CURRENT_TIME
          AND si.end_time   >  CURRENT_TIME
          AND si.status IN ('scheduled','active')
    """
    params = []
    if class_id: q += " AND si.class_id = %s"; params.append(class_id)
    if professor_id:
        q += """ AND (si.professor_id = %s
                  OR (si.professor_id IS NULL AND si.subject_id IN (
                      SELECT id FROM subjects WHERE professor_id = %s
                  )))"""
        params += [professor_id, professor_id]
    q += " ORDER BY si.start_time LIMIT 1"
    cursor.execute(q, params)
    row = cursor.fetchone()
    return _si_row(row) if row else None


def generate_from_schedule(start_date: str, end_date: str,
                            class_id: int = None) -> int:
    """Generate session_instances from schedule_slots for a date range (skips vacation dates)."""
    from vacations.service import is_vacation_date
    q = """
        SELECT id, subject_id, professor_id, class_id, day_of_week, start_time, end_time
        FROM schedule_slots WHERE is_active IS NOT FALSE
    """
    params = []
    if class_id:
        q += " AND class_id = %s"
        params.append(class_id)
    cursor.execute(q, params)
    slots = cursor.fetchall()

    start   = date_type.fromisoformat(start_date)
    end     = date_type.fromisoformat(end_date)
    count   = 0
    current = start
    while current <= end:
        if is_vacation_date(current):
            current += timedelta(days=1)
            continue
        wd = current.weekday() + 1  # 1=Mon … 5=Fri
        for slot_id, subject_id, professor_id, cls_id, dow, st, et in slots:
            if dow == wd:
                cursor.execute("""
                    SELECT id FROM session_instances
                    WHERE class_id = %s AND session_date = %s AND start_time = %s
                """, (cls_id, current, st))
                if not cursor.fetchone():
                    cursor.execute("""
                        INSERT INTO session_instances
                            (slot_id, subject_id, professor_id, class_id,
                             session_date, start_time, end_time, session_type)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,'regular')
                    """, (slot_id, subject_id, professor_id, cls_id, current, st, et))
                    count += 1
        current += timedelta(days=1)
    return count


# ─────────────────────────────────────────────────────────────
# ATTENDANCE HELPERS (session-aware)
# ─────────────────────────────────────────────────────────────

def determine_status(session_start: str, scan_time: str, threshold: int = 10) -> str:
    """Return 'Retard' if scan is >threshold minutes after session start, else 'Present'."""
    base = "2000-01-01 "
    dt_start = datetime.strptime(base + session_start[:5], "%Y-%m-%d %H:%M")
    dt_scan  = datetime.strptime(base + scan_time[:5],     "%Y-%m-%d %H:%M")
    return "Retard" if (dt_scan - dt_start).total_seconds() / 60 > threshold else "Present"


# ─────────────────────────────────────────────────────────────
# TODAY'S SESSIONS OVERVIEW (attendance page)
# ─────────────────────────────────────────────────────────────

def get_today_sessions_overview() -> list:
    """
    Today's sessions with live attendance counts.
    Used by the admin attendance page to display session cards.
    """
    today = date_type.today()
    try:
        _ensure_instances_for_range(today, today)
    except Exception as e:
        print(f"[get_today_sessions_overview] _ensure_instances_for_range error: {e}")
    cur = conn.cursor()
    cur.execute("""
        SELECT si.id,
               si.start_time, si.end_time, si.status,
               s.id   AS subject_id, s.name AS subject_name,
               c.id   AS class_id,   c.name AS class_name,
               COALESCE(CONCAT(p.first_name, ' ', p.last_name), 'Non assigné') AS professor_name,
               (SELECT COUNT(*) FROM students WHERE class_id = si.class_id) AS total_students,
               COUNT(a.id)                                                         AS scanned,
               SUM(CASE WHEN LOWER(a.status) = 'present'              THEN 1 ELSE 0 END) AS present_c,
               SUM(CASE WHEN LOWER(a.status) IN ('late','retard')     THEN 1 ELSE 0 END) AS late_c,
               SUM(CASE WHEN LOWER(a.status) = 'absent'               THEN 1 ELSE 0 END) AS absent_db
        FROM session_instances si
        JOIN subjects     s  ON s.id  = si.subject_id
        JOIN classes      c  ON c.id  = si.class_id
        LEFT JOIN professors p  ON p.id  = si.professor_id
        LEFT JOIN attendance a  ON a.session_id = si.id
        WHERE si.session_date = CURRENT_DATE
        GROUP BY si.id, s.id, s.name, c.id, c.name, p.first_name, p.last_name
        ORDER BY si.start_time, c.name
    """)
    rows = cur.fetchall()
    cur.close()

    now_str = datetime.now().strftime("%H:%M")
    result  = []

    for r in rows:
        start_str  = str(r[1])[:5]
        end_str    = str(r[2])[:5]
        db_status  = r[3]
        total_stu  = r[9]  or 0
        scanned    = r[10] or 0
        present_c  = r[11] or 0
        late_c     = r[12] or 0
        absent_db  = r[13] or 0

        # Compute display status from DB status + current time
        if db_status == "closed":
            display_status = "closed"
        elif now_str >= start_str and now_str < end_str:
            display_status = "active"
        elif now_str >= end_str:
            display_status = "ended"   # time-expired but not yet DB-closed
        else:
            display_status = "upcoming"

        # Absent: DB-recorded absents + unscanned students in closed OR ended sessions
        is_over       = display_status in ("closed", "ended")
        virtual_abs   = max(0, total_stu - scanned) if is_over else 0
        total_absent  = absent_db + virtual_abs
        not_scanned   = max(0, total_stu - scanned) if not is_over else 0

        result.append({
            "session_id":     r[0],
            "start_time":     start_str,
            "end_time":       end_str,
            "status":         display_status,
            "subject_id":     r[4],
            "subject_name":   r[5],
            "class_id":       r[6],
            "class_name":     r[7],
            "professor_name": r[8],
            "total_students": total_stu,
            "present":        present_c,
            "late":           late_c,
            "absent":         total_absent,
            "not_scanned":    not_scanned,
        })

    return result


def check_duplicate(student_id: int, session_id: int) -> bool:
    cursor.execute(
        "SELECT id FROM attendance WHERE student_id = %s AND session_id = %s",
        (student_id, session_id)
    )
    return bool(cursor.fetchone())


def get_session_attendance(session_id: int) -> list:
    cursor.execute("""
        SELECT a.id, a.student_id, a.date, a.time, a.status,
               CONCAT(s.first_name,' ',s.last_name) AS student_name, s.email
        FROM attendance a
        JOIN students s ON a.student_id = s.id
        WHERE a.session_id = %s
        ORDER BY a.time
    """, (session_id,))
    cols = ["id","student_id","date","time","status","student_name","email"]
    result = []
    for r in cursor.fetchall():
        d = dict(zip(cols, r))
        d["date"] = str(d["date"])
        d["time"] = str(d["time"])[:5]
        result.append(d)
    return result


def get_student_subject_stats(student_id: int) -> list:
    """Per-subject attendance breakdown for a student (only for session-linked records)."""
    cursor.execute("""
        SELECT s.id, s.name, COALESCE(s.code,''),
               COUNT(a.id)                                                       AS total,
               SUM(CASE WHEN LOWER(a.status)='present'              THEN 1 ELSE 0 END) AS present_c,
               SUM(CASE WHEN LOWER(a.status) IN ('retard','late') THEN 1 ELSE 0 END) AS late_c,
               SUM(CASE WHEN LOWER(a.status)='absent'              THEN 1 ELSE 0 END) AS absent_c
        FROM attendance a
        JOIN session_instances si ON a.session_id = si.id
        JOIN subjects          s  ON si.subject_id = s.id
        WHERE a.student_id = %s
        GROUP BY s.id, s.name, s.code
        ORDER BY s.name
    """, (student_id,))
    result = []
    for r in cursor.fetchall():
        total = r[3] or 1
        result.append({
            "subject_id": r[0], "subject_name": r[1], "subject_code": r[2],
            "total": r[3], "present": r[4], "late": r[5], "absent": r[6],
            "rate": round((r[4] + r[5]) / total * 100),
        })
    return result


def get_professor_stats(professor_id: int) -> dict:
    cursor.execute("""
        SELECT
            COUNT(DISTINCT si.id)         AS sessions,
            COUNT(DISTINCT si.subject_id) AS subjects,
            COUNT(DISTINCT si.class_id)   AS classes,
            COUNT(a.id)                   AS total_att,
            SUM(CASE WHEN LOWER(a.status)='present'              THEN 1 ELSE 0 END) AS present_c,
            SUM(CASE WHEN LOWER(a.status) IN ('late','retard')  THEN 1 ELSE 0 END) AS late_c,
            SUM(CASE WHEN LOWER(a.status)='absent'              THEN 1 ELSE 0 END) AS absent_c
        FROM session_instances si
        LEFT JOIN attendance a ON a.session_id = si.id
        WHERE si.professor_id = %s
           OR (si.professor_id IS NULL AND si.subject_id IN (
               SELECT id FROM subjects WHERE professor_id = %s
           ))
    """, (professor_id, professor_id))
    row = cursor.fetchone()
    if not row:
        return {}
    cols = ["sessions","subjects","classes","total_att","present","late","absent"]
    return dict(zip(cols, row))


def get_class_session_stats(class_id: int) -> dict:
    """Summary statistics for all sessions of a class."""
    cursor.execute("""
        SELECT
            COUNT(DISTINCT si.id)   AS total_sessions,
            COUNT(a.id)             AS total_records,
            SUM(CASE WHEN LOWER(a.status)='present'              THEN 1 ELSE 0 END) AS present_c,
            SUM(CASE WHEN LOWER(a.status) IN ('late','retard')  THEN 1 ELSE 0 END) AS late_c,
            SUM(CASE WHEN LOWER(a.status)='absent'              THEN 1 ELSE 0 END) AS absent_c
        FROM session_instances si
        LEFT JOIN attendance a ON a.session_id = si.id
        WHERE si.class_id = %s
    """, (class_id,))
    row = cursor.fetchone()
    if not row:
        return {}
    cols = ["total_sessions","total_records","present","late","absent"]
    return dict(zip(cols, row))


# ─────────────────────────────────────────────────────────────
# SESSION CONFLICT CHECK
# ─────────────────────────────────────────────────────────────

def check_instance_conflict(class_id: int, session_date: str, start_time: str,
                             end_time: str, exclude_id: int = None,
                             exclude_slot_id: int = None) -> bool:
    """
    Return True if the class already has an overlapping session on this date.

    Checks TWO sources:
      1. session_instances  — actual scheduled/active/closed sessions (all types)
      2. schedule_slots     — recurring template; catches conflicts even when
                              instances haven't been generated for the week yet

    Overlap condition (canonical):  existing_start < new_end  AND  existing_end > new_start
    """
    cur = conn.cursor()

    # ── 1. Check session_instances (all types: regular, extra, makeup) ──────
    q = """
        SELECT id FROM session_instances
        WHERE class_id    = %s
          AND session_date = %s
          AND start_time   < %s::TIME
          AND end_time     > %s::TIME
          AND status      != 'cancelled'
    """
    params = [class_id, session_date, end_time, start_time]
    if exclude_id:
        q += " AND id != %s"
        params.append(exclude_id)
    cur.execute(q, params)
    if cur.fetchone():
        cur.close()
        return True

    # ── 2. Check schedule_slots (recurring template, catches un-generated weeks) ──
    q2 = """
        SELECT id FROM schedule_slots
        WHERE class_id    = %s
          AND is_active   = TRUE
          AND day_of_week = EXTRACT(ISODOW FROM %s::DATE)::INTEGER
          AND start_time  < %s::TIME
          AND end_time    > %s::TIME
    """
    p2 = [class_id, session_date, end_time, start_time]
    if exclude_slot_id:
        q2 += " AND id != %s"
        p2.append(exclude_slot_id)
    cur.execute(q2, p2)
    row = cur.fetchone()
    cur.close()
    return bool(row)


def check_professor_conflict(professor_id: int, session_date: str, start_time: str,
                              end_time: str, exclude_id: int = None,
                              exclude_slot_id: int = None) -> bool:
    """
    Return True if the professor already has an overlapping session on this date.

    Checks TWO sources:
      1. session_instances — actual instances assigned to this professor (all types)
      2. schedule_slots    — recurring template; catches conflicts with regular
                             weekly slots that haven't been instantiated yet

    Overlap condition (canonical):  existing_start < new_end  AND  existing_end > new_start
    """
    cur = conn.cursor()

    # ── 1. Check session_instances ───────────────────────────────────────────
    q = """
        SELECT id FROM session_instances
        WHERE professor_id = %s
          AND session_date  = %s
          AND start_time    < %s::TIME
          AND end_time      > %s::TIME
          AND status       != 'cancelled'
    """
    params = [professor_id, session_date, end_time, start_time]
    if exclude_id:
        q += " AND id != %s"
        params.append(exclude_id)
    cur.execute(q, params)
    if cur.fetchone():
        cur.close()
        return True

    # ── 2. Check schedule_slots (recurring template) ─────────────────────────
    q2 = """
        SELECT id FROM schedule_slots
        WHERE professor_id = %s
          AND is_active    = TRUE
          AND day_of_week  = EXTRACT(ISODOW FROM %s::DATE)::INTEGER
          AND start_time   < %s::TIME
          AND end_time     > %s::TIME
    """
    p2 = [professor_id, session_date, end_time, start_time]
    if exclude_slot_id:
        q2 += " AND id != %s"
        p2.append(exclude_slot_id)
    cur.execute(q2, p2)
    row = cur.fetchone()
    cur.close()
    return bool(row)


# ─────────────────────────────────────────────────────────────
# AUTO-CLOSE EXPIRED SESSIONS + MARK ABSENT
# ─────────────────────────────────────────────────────────────

def close_expired_sessions() -> dict:
    """Close sessions whose end time has passed and auto-insert Absent for unscanned students."""
    cur = conn.cursor()
    cur.execute("""
        SELECT id, class_id, session_date
        FROM session_instances
        WHERE status IN ('scheduled', 'active')
          AND status != 'cancelled'
          AND (
               session_date < CURRENT_DATE
            OR (session_date = CURRENT_DATE AND end_time <= CURRENT_TIME)
          )
    """)
    expired = cur.fetchall()

    closed_count = 0
    absent_count = 0

    for sess_id, class_id, sess_date in expired:
        cur.execute(
            "UPDATE session_instances SET status = 'closed' WHERE id = %s",
            (sess_id,)
        )
        # Students in the class who have NO attendance record for this session
        cur.execute("""
            SELECT s.id FROM students s
            WHERE s.class_id = %s
              AND s.id NOT IN (
                  SELECT student_id FROM attendance WHERE session_id = %s
              )
        """, (class_id, sess_id))
        absent_ids = [r[0] for r in cur.fetchall()]

        for student_id in absent_ids:
            cur.execute("""
                INSERT INTO attendance (student_id, date, time, status, session_id)
                VALUES (%s, %s, NULL, 'Absent', %s)
            """, (student_id, sess_date, sess_id))
            absent_count += 1

        closed_count += 1

    cur.close()
    return {"closed_sessions": closed_count, "absent_records": absent_count}


def close_single_session(session_id: int) -> dict:
    """Close a specific session and auto-insert Absent for unscanned students."""
    cur = conn.cursor()
    cur.execute(
        "SELECT id, class_id, session_date, status FROM session_instances WHERE id = %s",
        (session_id,)
    )
    row = cur.fetchone()
    if not row:
        cur.close()
        return {"error": "Session not found"}

    sess_id, class_id, sess_date, current_status = row
    if current_status == 'closed':
        cur.close()
        return {"already_closed": True, "absent_records": 0}
    if current_status == 'cancelled':
        cur.close()
        return {"error": "Cannot close a cancelled session"}

    cur.execute("UPDATE session_instances SET status = 'closed' WHERE id = %s", (sess_id,))

    cur.execute("""
        SELECT s.id FROM students s
        WHERE s.class_id = %s
          AND s.id NOT IN (SELECT student_id FROM attendance WHERE session_id = %s)
    """, (class_id, sess_id))
    absent_ids = [r[0] for r in cur.fetchall()]

    for student_id in absent_ids:
        cur.execute("""
            INSERT INTO attendance (student_id, date, time, status, session_id)
            VALUES (%s, %s, NULL, 'Absent', %s)
        """, (student_id, sess_date, sess_id))

    cur.close()
    return {"closed": True, "absent_records": len(absent_ids)}


# ─────────────────────────────────────────────────────────────
# PROFESSOR PER-SESSION ANALYTICS
# ─────────────────────────────────────────────────────────────

def _ensure_instances_for_range(start_date, end_date) -> None:
    """
    Lazily generate missing session_instances from schedule_slots for a date range.
    Uses 3 bulk queries + one batch insert — safe to call on every request.
    """
    if isinstance(start_date, str):
        start_date = date_type.fromisoformat(start_date)
    if isinstance(end_date, str):
        end_date = date_type.fromisoformat(end_date)

    # Safety cap: never auto-generate more than 180 days at once
    if (end_date - start_date).days > 180:
        start_date = end_date - timedelta(days=180)

    cur = conn.cursor()

    # 1. All active schedule slots (IS NOT FALSE accepts both TRUE and NULL)
    cur.execute("""
        SELECT id, subject_id, professor_id, class_id, day_of_week, start_time, end_time
        FROM schedule_slots WHERE is_active IS NOT FALSE
    """)
    slots = cur.fetchall()
    if not slots:
        cur.close()
        return

    # 2. Vacation ranges overlapping this period — one query instead of per-day checks
    cur.execute("""
        SELECT start_date, end_date FROM vacation_weeks
        WHERE end_date >= %s AND start_date <= %s
    """, (start_date, end_date))
    vac_ranges = [(r[0], r[1]) for r in cur.fetchall()]

    def is_vac(d):
        return any(s <= d <= e for s, e in vac_ranges)

    # 3. Existing session_instances in range — one query to skip duplicates
    class_ids = list({s[3] for s in slots})
    ph = ','.join(['%s'] * len(class_ids))
    cur.execute(f"""
        SELECT class_id, session_date, start_time::text
        FROM session_instances
        WHERE class_id IN ({ph}) AND session_date >= %s AND session_date <= %s
    """, class_ids + [start_date, end_date])
    existing = {(r[0], r[1], r[2][:5]) for r in cur.fetchall()}

    # 4. Build insert list
    today      = date_type.today()
    to_insert  = []
    current    = start_date
    while current <= end_date:
        dow = current.weekday() + 1  # 1=Mon … 5=Fri
        if dow <= 5 and not is_vac(current):
            for slot_id, subject_id, prof_id, class_id, slot_dow, st, et in slots:
                if slot_dow == dow:
                    key = (class_id, current, str(st)[:5])
                    if key not in existing:
                        status = 'closed' if current < today else 'scheduled'
                        to_insert.append((slot_id, subject_id, prof_id, class_id,
                                          current, st, et, status))
                        existing.add(key)   # prevent duplicates within same call
        current += timedelta(days=1)

    # 5. Batch insert
    if to_insert:
        cur.executemany("""
            INSERT INTO session_instances
                (slot_id, subject_id, professor_id, class_id,
                 session_date, start_time, end_time, session_type, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, 'regular', %s)
        """, to_insert)

    cur.close()


def get_professor_session_analytics(professor_id: int) -> list:
    """Per-session attendance breakdown for a professor's sessions."""
    today = date_type.today()
    try:
        _ensure_instances_for_range(today - timedelta(days=90), today)
    except Exception as e:
        print(f"[get_professor_session_analytics] _ensure_instances_for_range error: {e}")
    cur = conn.cursor()
    cur.execute("""
        SELECT si.id, si.session_date, si.start_time, si.end_time, si.status,
               s.name  AS subject_name,
               c.name  AS class_name,
               c.id    AS class_id,
               (SELECT COUNT(*) FROM students WHERE class_id = si.class_id) AS total_students,
               COUNT(a.id) AS scanned,
               SUM(CASE WHEN LOWER(a.status) = 'present' THEN 1 ELSE 0 END)            AS present_c,
               SUM(CASE WHEN LOWER(a.status) IN ('late','retard') THEN 1 ELSE 0 END)   AS late_c,
               SUM(CASE WHEN LOWER(a.status) = 'absent'  THEN 1 ELSE 0 END)            AS absent_c
        FROM session_instances si
        JOIN subjects  s ON s.id = si.subject_id
        JOIN classes   c ON c.id = si.class_id
        LEFT JOIN attendance a ON a.session_id = si.id
        WHERE si.professor_id = %s
           OR (si.professor_id IS NULL AND si.subject_id IN (
               SELECT id FROM subjects WHERE professor_id = %s
           ))
        GROUP BY si.id, s.name, c.name, c.id
        ORDER BY si.session_date DESC, si.start_time DESC
    """, (professor_id, professor_id))
    rows = cur.fetchall()
    cur.close()

    result = []
    for r in rows:
        total_stu  = r[8] or 0
        scanned    = r[9] or 0
        present_c  = r[10] or 0
        late_c     = r[11] or 0
        absent_db  = r[12] or 0
        db_status  = r[4]           # 'scheduled', 'active', 'closed'
        sess_date  = r[1]           # date object
        start_t    = r[2]           # time object
        end_t      = r[3]           # time object

        # Use shared helper — handles DB-closed, time-expired, and active correctly
        eff_status = _compute_effective_status(db_status, sess_date, start_t, end_t)

        # Unscanned students are absent for any closed/ended session
        is_past = eff_status == 'closed'
        virtual_absent = max(0, total_stu - scanned) if is_past else 0
        total_absent   = absent_db + virtual_absent
        rate = round((present_c + late_c) / total_stu * 100, 1) if total_stu else 0.0
        result.append({
            "session_id":      r[0],
            "session_date":    str(r[1]),
            "start_time":      str(r[2])[:5],
            "end_time":        str(r[3])[:5],
            "status":          eff_status,
            "db_status":       db_status,
            "subject_name":    r[5],
            "class_name":      r[6],
            "class_id":        r[7],
            "total_students":  total_stu,
            "present":         present_c,
            "late":            late_c,
            "absent":          total_absent,
            "attendance_rate": rate,
        })
    return result


# ─────────────────────────────────────────────────────────────
# SESSION CANCELLATION
# ─────────────────────────────────────────────────────────────

def cancel_session(session_id: int, reason: str, cancelled_by: str) -> dict:
    """Cancel a session (must not be already closed). Adds cancellation metadata."""
    cur = conn.cursor()
    cur.execute(
        "SELECT id, status FROM session_instances WHERE id = %s", (session_id,)
    )
    row = cur.fetchone()
    if not row:
        cur.close()
        return {"error": "Session introuvable"}
    if row[1] == "closed":
        cur.close()
        return {"error": "Impossible d'annuler une séance déjà clôturée"}
    if row[1] == "cancelled":
        cur.close()
        return {"error": "La séance est déjà annulée"}
    cur.execute("""
        UPDATE session_instances
        SET status              = 'cancelled',
            cancellation_reason = %s,
            cancelled_by        = %s,
            cancelled_at        = NOW()
        WHERE id = %s
    """, (reason, cancelled_by, session_id))
    cur.close()
    return {"cancelled": True, "session_id": session_id}


def restore_session(session_id: int) -> dict:
    """Restore a cancelled session back to 'scheduled', clearing cancellation metadata."""
    cur = conn.cursor()
    cur.execute("SELECT id, status FROM session_instances WHERE id = %s", (session_id,))
    row = cur.fetchone()
    if not row:
        cur.close()
        return {"error": "Session introuvable"}
    if row[1] != "cancelled":
        cur.close()
        return {"error": "Cette séance n'est pas annulée"}
    cur.execute("""
        UPDATE session_instances
        SET status              = 'scheduled',
            cancellation_reason = NULL,
            cancelled_by        = NULL,
            cancelled_at        = NULL
        WHERE id = %s
    """, (session_id,))
    cur.close()
    return {"restored": True, "session_id": session_id}


def _ensure_cancellation_columns():
    """Add cancellation columns to session_instances if they don't exist."""
    cur = conn.cursor()
    for col, typedef in [
        ("cancellation_reason", "TEXT"),
        ("cancelled_by",        "VARCHAR(100)"),
        ("cancelled_at",        "TIMESTAMP"),
    ]:
        cur.execute(f"""
            ALTER TABLE session_instances
            ADD COLUMN IF NOT EXISTS {col} {typedef}
        """)
    cur.close()


# ─────────────────────────────────────────────────────────────
# FULL SESSION ATTENDANCE (all students, computed absent)
# ─────────────────────────────────────────────────────────────

def get_session_full_attendance(session_id: int) -> Optional[dict]:
    """Complete student list for a session with Absent computed for unscanned students."""
    sess = get_instance(session_id)
    if not sess:
        return None

    cur = conn.cursor()
    cur.execute("""
        SELECT s.id, s.first_name, s.last_name, s.email
        FROM students s
        WHERE s.class_id = %s
        ORDER BY s.last_name, s.first_name
    """, (sess["class_id"],))
    students = cur.fetchall()

    cur.execute("""
        SELECT a.id, a.student_id, a.date, a.time, a.status
        FROM attendance a
        WHERE a.session_id = %s
    """, (session_id,))
    att_map = {r[1]: r for r in cur.fetchall()}
    cur.close()

    is_closed = sess["status"] == "closed"
    records   = []
    for stu in students:
        sid = stu[0]
        if sid in att_map:
            r = att_map[sid]
            records.append({
                "student_id":    sid,
                "student_name":  f"{stu[1]} {stu[2]}",
                "email":         stu[3],
                "attendance_id": r[0],
                "date":          str(r[2]),
                "time":          str(r[3])[:5] if r[3] else None,
                "status":        r[4],
            })
        else:
            records.append({
                "student_id":    sid,
                "student_name":  f"{stu[1]} {stu[2]}",
                "email":         stu[3],
                "attendance_id": None,
                "date":          sess["session_date"],
                "time":          None,
                "status":        "Absent" if is_closed else "Not scanned",
            })

    total   = len(records)
    present = sum(1 for r in records if (r["status"] or "").lower() == "present")
    late    = sum(1 for r in records if (r["status"] or "").lower() in ("late", "retard"))
    absent  = sum(1 for r in records if (r["status"] or "").lower() == "absent")

    return {
        "session":    sess,
        "attendance": records,
        "stats": {
            "total":           total,
            "present":         present,
            "late":            late,
            "absent":          absent,
            "not_scanned":     total - present - late - absent,
            "attendance_rate": round((present + late) / total * 100, 1) if total else 0.0,
        },
    }

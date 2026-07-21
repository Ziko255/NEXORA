from database import cursor, conn
from utils.auth import hash_password, verify_password, create_access_token


# ── helpers ──────────────────────────────────────────────────────────────────

def _row_to_prof(row) -> dict:
    return {
        "id":               row[0],
        "first_name":       row[1],
        "last_name":        row[2],
        "fullname":         f"{row[1]} {row[2]}",
        "email":            row[3],
        "department":       row[4],
        "specialty":        row[5],
        "assigned_classes": row[6] or [],
        "created_at":       str(row[7]) if row[7] else None,
    }


# ── auth ──────────────────────────────────────────────────────────────────────

def authenticate(email: str, password: str) -> dict | None:
    cursor.execute(
        "SELECT id, first_name, last_name, email, department, specialty, password_hash "
        "FROM professors WHERE email = %s",
        (email,),
    )
    row = cursor.fetchone()
    if not row:
        return None
    stored_hash = row[6]
    # Support both bcrypt hashes (created via UI) and plain-text (seeded via SQL)
    try:
        ok = verify_password(password, stored_hash)
    except Exception:
        ok = False
    if not ok:
        ok = (password == stored_hash)
    if not ok:
        return None
    row = row[:6]  # drop password_hash before building response
    token = create_access_token({
        "sub":   str(row[0]),
        "role":  "professor",
        "email": row[3],
    })
    return {
        "access_token": token,
        "token_type":   "bearer",
        "professor": {
            "id":         row[0],
            "fullname":   f"{row[1]} {row[2]}",
            "email":      row[3],
            "department": row[4],
            "specialty":  row[5],
            "role":       "professor",
        },
    }


# ── CRUD ──────────────────────────────────────────────────────────────────────

def get_all() -> list[dict]:
    cursor.execute(
        """
        SELECT p.id, p.first_name, p.last_name, p.email, p.department,
               p.specialty,
               ARRAY_AGG(c.name) FILTER (WHERE c.name IS NOT NULL) AS classes,
               p.created_at
        FROM professors p
        LEFT JOIN professor_classes pc ON pc.professor_id = p.id
        LEFT JOIN classes c            ON c.id = pc.class_id
        GROUP BY p.id
        ORDER BY p.last_name
        """
    )
    return [_row_to_prof(r) for r in cursor.fetchall()]


def get_by_id(professor_id: int) -> dict | None:
    cursor.execute(
        """
        SELECT p.id, p.first_name, p.last_name, p.email, p.department,
               p.specialty,
               ARRAY_AGG(c.name) FILTER (WHERE c.name IS NOT NULL) AS classes,
               p.created_at
        FROM professors p
        LEFT JOIN professor_classes pc ON pc.professor_id = p.id
        LEFT JOIN classes c            ON c.id = pc.class_id
        WHERE p.id = %s
        GROUP BY p.id
        """,
        (professor_id,),
    )
    row = cursor.fetchone()
    return _row_to_prof(row) if row else None


def create(data: dict) -> dict:
    email = data["email"].strip().lower()
    cursor.execute("SELECT id FROM professors WHERE LOWER(email) = %s", (email,))
    if cursor.fetchone():
        raise ValueError("email_exists")
    try:
        cursor.execute(
            """
            INSERT INTO professors (first_name, last_name, email, password_hash,
                                    department, specialty)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                data["first_name"],
                data["last_name"],
                email,
                hash_password(data["password"]),
                data["department"].upper(),
                data.get("specialty", ""),
            ),
        )
        new_id = cursor.fetchone()[0]
        if data.get("assigned_classes"):
            _sync_classes(new_id, data["assigned_classes"])
        return get_by_id(new_id)
    except Exception:
        conn.rollback()
        raise


def update(professor_id: int, data: dict) -> dict | None:
    if "email" in data:
        email = data["email"].strip().lower()
        cursor.execute(
            "SELECT id FROM professors WHERE LOWER(email) = %s AND id != %s",
            (email, professor_id),
        )
        if cursor.fetchone():
            raise ValueError("email_exists")
        data["email"] = email
    fields, values = [], []
    for col in ("first_name", "last_name", "email", "department", "specialty"):
        if col in data:
            fields.append(f"{col} = %s")
            if col == "department":
                values.append(data[col].upper())
            elif col == "email":
                values.append(data[col].strip().lower())
            else:
                values.append(data[col])
    if "password" in data:
        fields.append("password_hash = %s")
        values.append(hash_password(data["password"]))

    try:
        if fields:
            values.append(professor_id)
            cursor.execute(
                f"UPDATE professors SET {', '.join(fields)} WHERE id = %s",
                values,
            )
        if "assigned_classes" in data:
            _sync_classes(professor_id, data["assigned_classes"])
    except Exception:
        conn.rollback()
        raise

    return get_by_id(professor_id)


def delete(professor_id: int) -> bool:
    cursor.execute("DELETE FROM professors WHERE id = %s RETURNING id", (professor_id,))
    return cursor.fetchone() is not None


def _sync_classes(professor_id: int, class_names: list[str]) -> None:
    cursor.execute("DELETE FROM professor_classes WHERE professor_id = %s", (professor_id,))
    for name in class_names:
        cursor.execute(
            """
            INSERT INTO professor_classes (professor_id, class_id)
            SELECT %s, id FROM classes WHERE name = %s
            ON CONFLICT DO NOTHING
            """,
            (professor_id, name.upper()),
        )


# ── class-level views ─────────────────────────────────────────────────────────

def get_assigned_classes(professor_id: int) -> list[dict]:
    cur = conn.cursor()
    # Try professor_classes + schedule_slots + session_instances
    cur.execute(
        """
        SELECT DISTINCT c.id, c.name, c.department, c.year
        FROM classes c
        WHERE c.id IN (
            SELECT class_id FROM professor_classes  WHERE professor_id = %s
            UNION
            SELECT class_id FROM schedule_slots     WHERE professor_id = %s AND is_active = true
            UNION
            SELECT class_id FROM session_instances  WHERE professor_id = %s
        )
        ORDER BY c.name
        """,
        (professor_id, professor_id, professor_id),
    )
    classes = cur.fetchall()

    # Fallback: show all classes in the professor's department
    if not classes:
        cur.execute(
            """
            SELECT DISTINCT c.id, c.name, c.department, c.year
            FROM classes c
            JOIN professors p ON p.department = c.department
            WHERE p.id = %s
            ORDER BY c.name
            """,
            (professor_id,),
        )
        classes = cur.fetchall()

    result = []
    for r in classes:
        cur.execute(
            "SELECT COUNT(*) FROM students WHERE class_id = %s", (r[0],)
        )
        cnt = cur.fetchone()[0]
        result.append({
            "id": r[0], "name": r[1], "department": r[2],
            "year": r[3], "student_count": cnt,
        })
    cur.close()
    return result


def get_class_students(professor_id: int, class_name: str) -> list[dict]:
    cur = conn.cursor()
    cur.execute(
        """
        SELECT s.id, s.first_name, s.last_name, s.email, s.category
        FROM students s
        JOIN classes c ON c.id = s.class_id
        WHERE c.name = %s
        ORDER BY s.last_name
        """,
        (class_name.upper(),),
    )
    rows = cur.fetchall()
    cur.close()
    return [
        {"id": r[0], "first_name": r[1], "last_name": r[2],
         "fullname": f"{r[1]} {r[2]}", "email": r[3], "category": r[4]}
        for r in rows
    ]


def get_class_student_stats(professor_id: int, class_name: str) -> list[dict]:
    """Per-student attendance stats for a class.
    Correctly handles sessions not yet auto-closed by computing virtual absences.
    """
    cur = conn.cursor()

    cur.execute("SELECT id FROM classes WHERE name = %s", (class_name.upper(),))
    row = cur.fetchone()
    if not row:
        cur.close()
        return []
    class_id = row[0]

    cur.execute("""
        SELECT id, first_name, last_name, email
        FROM students WHERE class_id = %s
        ORDER BY last_name, first_name
    """, (class_id,))
    student_rows = cur.fetchall()
    if not student_rows:
        cur.close()
        return []

    student_ids = {r[0] for r in student_rows}
    stats = {r[0]: {
        "id": r[0], "first_name": r[1], "last_name": r[2],
        "fullname": f"{r[1]} {r[2]}", "email": r[3],
        "present": 0, "late": 0, "absent": 0, "total": 0,
    } for r in student_rows}

    # All ended sessions for this professor's class only
    cur.execute("""
        SELECT id FROM session_instances
        WHERE class_id = %s
          AND professor_id = %s
          AND (
               session_date < CURRENT_DATE
            OR (session_date = CURRENT_DATE AND end_time <= CURRENT_TIME)
          )
    """, (class_id, professor_id))
    session_ids = [r[0] for r in cur.fetchall()]

    if not session_ids:
        cur.close()
        return list(stats.values())

    placeholders = ",".join(["%s"] * len(session_ids))
    cur.execute(
        f"SELECT session_id, student_id, status FROM attendance WHERE session_id IN ({placeholders})",
        session_ids,
    )

    # Map: session_id → {student_id: status}
    session_att: dict = {}
    for sess_id, stu_id, status in cur.fetchall():
        session_att.setdefault(sess_id, {})[stu_id] = status

    cur.close()

    for sess_id in session_ids:
        att = session_att.get(sess_id, {})
        for stu_id in student_ids:
            stats[stu_id]["total"] += 1
            if stu_id in att:
                s = att[stu_id].lower()
                if s == "present":
                    stats[stu_id]["present"] += 1
                elif s in ("late", "retard"):
                    stats[stu_id]["late"] += 1
                else:
                    stats[stu_id]["absent"] += 1
            else:
                # Session ended but no record → absent (auto-close not yet run or truly absent)
                stats[stu_id]["absent"] += 1

    return list(stats.values())


def get_class_attendance(professor_id: int, class_name: str,
                         date_from: str = None, date_to: str = None) -> list[dict]:
    params = [class_name.upper()]
    date_filter = ""
    if date_from:
        date_filter += " AND a.date >= %s"
        params.append(date_from)
    if date_to:
        date_filter += " AND a.date <= %s"
        params.append(date_to)

    cur = conn.cursor()
    cur.execute(
        f"""
        SELECT a.id, s.id, s.first_name, s.last_name, a.date, a.time, a.status
        FROM attendance a
        JOIN students s ON s.id = a.student_id
        JOIN classes c  ON c.id = s.class_id
        WHERE c.name = %s {date_filter}
        ORDER BY a.date DESC, a.time DESC
        """,
        params,
    )
    rows = cur.fetchall()
    cur.close()
    return [
        {
            "attendance_id": r[0],
            "student_id":    r[1],
            "student_name":  f"{r[2]} {r[3]}",
            "date":          str(r[4]),
            "time":          str(r[5]),
            "status":        r[6],
        }
        for r in rows
    ]

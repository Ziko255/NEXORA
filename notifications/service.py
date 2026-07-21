from database import cursor


def get_notifications(recipient_type: str, recipient_id: int,
                      unread_only: bool = False) -> list[dict]:
    sql = """
        SELECT id, recipient_type, recipient_id, title, message,
               type, is_read, created_at
        FROM notifications
        WHERE recipient_type = %s AND recipient_id = %s
    """
    if unread_only:
        sql += " AND is_read = FALSE"
    sql += " ORDER BY created_at DESC LIMIT 100"

    cursor.execute(sql, (recipient_type, recipient_id))
    return [_row(r) for r in cursor.fetchall()]


def get_unread_count(recipient_type: str, recipient_id: int) -> int:
    cursor.execute(
        "SELECT COUNT(*) FROM notifications WHERE recipient_type=%s AND recipient_id=%s AND is_read=FALSE",
        (recipient_type, recipient_id),
    )
    return cursor.fetchone()[0]


def create(recipient_type: str, recipient_id: int, title: str,
           message: str, notif_type: str = "info") -> dict:
    cursor.execute(
        """
        INSERT INTO notifications (recipient_type, recipient_id, title, message, type)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id, recipient_type, recipient_id, title, message, type, is_read, created_at
        """,
        (recipient_type, recipient_id, title, message, notif_type),
    )
    return _row(cursor.fetchone())


def mark_read(notification_id: int) -> bool:
    cursor.execute(
        "UPDATE notifications SET is_read=TRUE WHERE id=%s RETURNING id",
        (notification_id,),
    )
    return cursor.fetchone() is not None


def mark_all_read(recipient_type: str, recipient_id: int) -> int:
    cursor.execute(
        """
        UPDATE notifications SET is_read=TRUE
        WHERE recipient_type=%s AND recipient_id=%s AND is_read=FALSE
        """,
        (recipient_type, recipient_id),
    )
    return cursor.rowcount


def delete(notification_id: int) -> bool:
    cursor.execute("DELETE FROM notifications WHERE id=%s RETURNING id", (notification_id,))
    return cursor.fetchone() is not None


def broadcast_to_class(class_name: str, title: str, message: str,
                       notif_type: str = "info") -> int:
    """Send a notification to every student in a class."""
    cursor.execute(
        """
        SELECT s.id FROM students s
        JOIN classes c ON c.id = s.class_id
        WHERE c.name = %s
        """,
        (class_name.upper(),),
    )
    student_ids = [r[0] for r in cursor.fetchall()]
    for sid in student_ids:
        create("student", sid, title, message, notif_type)
    return len(student_ids)


# ── alert helpers (called by other services) ─────────────────────────────────

def alert_absence(student_id: int, date: str) -> None:
    create(
        "student", student_id,
        "Absence enregistrée",
        f"Une absence a été enregistrée le {date}. Vous pouvez soumettre une justification.",
        "warning",
    )


def alert_risk(student_id: int, risk_level: str) -> None:
    msgs = {
        "medium":   "Votre taux de présence baisse. Pensez à améliorer votre assiduité.",
        "high":     "Attention : votre taux d'absence est élevé. Contactez votre professeur.",
        "critical": "URGENT : votre taux d'absence dépasse 30 %. Risque d'exclusion.",
    }
    msg = msgs.get(risk_level)
    if msg:
        create("student", student_id, f"Alerte niveau {risk_level.upper()}", msg, "danger")


# ── private ───────────────────────────────────────────────────────────────────

def _row(r) -> dict:
    return {
        "id":             r[0],
        "recipient_type": r[1],
        "recipient_id":   r[2],
        "title":          r[3],
        "message":        r[4],
        "type":           r[5],
        "is_read":        r[6],
        "created_at":     str(r[7]),
    }

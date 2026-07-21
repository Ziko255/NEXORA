from database import cursor
from datetime import date, timedelta


RISK_LEVELS = {
    "low":      (0,    10),
    "medium":   (10,   20),
    "high":     (20,   30),
    "critical": (30,  100),
}

RECOMMENDATIONS = {
    "low":      "Excellent attendance. Keep it up!",
    "medium":   "Attendance is slightly below target. Try not to miss more sessions.",
    "high":     "Attendance is concerning. Contact your professor and submit justifications for absences.",
    "critical": "Critical attendance risk. Immediate action required — risk of academic exclusion.",
}


def calculate_risk_level(student_id: int) -> dict:
    cursor.execute(
        """
        SELECT
            COUNT(*) FILTER (WHERE status='Absent')  AS absences,
            COUNT(*) FILTER (WHERE status='Present') AS presents,
            COUNT(*) FILTER (WHERE status='Retard')  AS lates,
            COUNT(*)                                 AS total
        FROM attendance
        WHERE student_id = %s
        """,
        (student_id,),
    )
    row = cursor.fetchone()
    absences, presents, lates, total = row

    absence_rate = round(absences / total * 100, 1) if total else 0.0
    attendance_rate = round(presents / total * 100, 1) if total else 100.0

    level = _level_for_rate(absence_rate)

    # Detect recent trend (last 14 days vs previous 14 days)
    trend = _detect_trend(student_id)

    return {
        "student_id":      student_id,
        "absence_rate":    absence_rate,
        "attendance_rate": attendance_rate,
        "total_sessions":  total,
        "absences":        absences,
        "presents":        presents,
        "lates":           lates,
        "risk_level":      level,
        "trend":           trend,
        "recommendation":  RECOMMENDATIONS[level],
    }


def get_at_risk_students(class_id: int | None = None,
                         min_absence_rate: float = 20.0) -> list[dict]:
    where = "WHERE s.class_id = %s" if class_id else "WHERE 1=1"
    params = [class_id] if class_id else []

    cursor.execute(
        f"""
        SELECT
            s.id, s.first_name, s.last_name, s.email, s.category,
            COUNT(*) FILTER (WHERE a.status='Absent')  AS absences,
            COUNT(*) FILTER (WHERE a.status='Present') AS presents,
            COUNT(*)                                   AS total
        FROM students s
        LEFT JOIN attendance a ON a.student_id = s.id
        {where}
        GROUP BY s.id
        HAVING COUNT(*) > 0
        ORDER BY absences DESC
        """,
        params,
    )
    rows = cursor.fetchall()

    result = []
    for r in rows:
        absence_rate = round(r[5] / r[7] * 100, 1) if r[7] else 0.0
        if absence_rate >= min_absence_rate:
            result.append({
                "student_id":    r[0],
                "name":          f"{r[1]} {r[2]}",
                "email":         r[3],
                "category":      r[4],
                "absences":      r[5],
                "presents":      r[6],
                "total":         r[7],
                "absence_rate":  absence_rate,
                "risk_level":    _level_for_rate(absence_rate),
            })
    return result


def _level_for_rate(absence_rate: float) -> str:
    for level, (lo, hi) in RISK_LEVELS.items():
        if lo <= absence_rate < hi:
            return level
    return "critical"


def _detect_trend(student_id: int) -> str:
    """Compare absence rate in last 14 days vs previous 14 days."""
    today = date.today()
    mid   = today - timedelta(days=14)
    start = today - timedelta(days=28)

    def _rate(d_from: date, d_to: date) -> float:
        cursor.execute(
            """
            SELECT
                COUNT(*) FILTER (WHERE status='Absent') AS abs,
                COUNT(*)                                AS total
            FROM attendance
            WHERE student_id=%s AND date >= %s AND date < %s
            """,
            (student_id, d_from, d_to),
        )
        r = cursor.fetchone()
        return r[0] / r[1] if r[1] else 0.0

    recent_rate = _rate(mid, today)
    prev_rate   = _rate(start, mid)

    if prev_rate == 0 and recent_rate == 0:
        return "stable"
    if recent_rate > prev_rate + 0.10:
        return "worsening"
    if recent_rate < prev_rate - 0.10:
        return "improving"
    return "stable"

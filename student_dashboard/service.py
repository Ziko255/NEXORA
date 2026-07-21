from database import cursor
from services.risk_service import calculate_risk_level


# ── summary stats ─────────────────────────────────────────────────────────────

def get_dashboard(student_id: int) -> dict | None:
    # Verify student exists
    cursor.execute("SELECT id, first_name, last_name, email, category FROM students WHERE id = %s", (student_id,))
    student = cursor.fetchone()
    if not student:
        return None

    cursor.execute(
        """
        SELECT
            COUNT(*) FILTER (WHERE status = 'Present') AS presents,
            COUNT(*) FILTER (WHERE status = 'Absent')  AS absences,
            COUNT(*) FILTER (WHERE status = 'Retard')  AS lates,
            COUNT(*)                                   AS total
        FROM attendance
        WHERE student_id = %s
        """,
        (student_id,),
    )
    row = cursor.fetchone()
    presents, absences, lates, total = row

    pct = round((presents / total * 100), 1) if total else 0.0
    risk = calculate_risk_level(student_id)

    # Last 7 days activity
    cursor.execute(
        """
        SELECT date, status
        FROM attendance
        WHERE student_id = %s AND date >= CURRENT_DATE - INTERVAL '7 days'
        ORDER BY date DESC
        """,
        (student_id,),
    )
    recent = [{"date": str(r[0]), "status": r[1]} for r in cursor.fetchall()]

    # Streak (consecutive present days)
    cursor.execute(
        """
        SELECT date FROM attendance
        WHERE student_id = %s AND status = 'Present'
        ORDER BY date DESC
        """,
        (student_id,),
    )
    streak = _calculate_streak([r[0] for r in cursor.fetchall()])

    return {
        "student": {
            "id":       student[0],
            "fullname": f"{student[1]} {student[2]}",
            "email":    student[3],
            "category": student[4],
        },
        "stats": {
            "attendance_percentage": pct,
            "total_sessions":        total,
            "presents":              presents,
            "absences":              absences,
            "lates":                 lates,
            "current_streak":        streak,
        },
        "risk":   risk,
        "recent": recent,
    }


def get_attendance_history(student_id: int, page: int = 1, limit: int = 20) -> dict:
    offset = (page - 1) * limit
    cursor.execute(
        """
        SELECT id, date, time, status
        FROM attendance
        WHERE student_id = %s
        ORDER BY date DESC, time DESC
        LIMIT %s OFFSET %s
        """,
        (student_id, limit, offset),
    )
    rows = cursor.fetchall()

    cursor.execute("SELECT COUNT(*) FROM attendance WHERE student_id = %s", (student_id,))
    total = cursor.fetchone()[0]

    return {
        "history": [
            {"id": r[0], "date": str(r[1]), "time": str(r[2]), "status": r[3]}
            for r in rows
        ],
        "pagination": {
            "page":        page,
            "limit":       limit,
            "total":       total,
            "total_pages": -(-total // limit),
        },
    }


def get_monthly_stats(student_id: int) -> list[dict]:
    cursor.execute(
        """
        SELECT
            TO_CHAR(date, 'YYYY-MM') AS month,
            COUNT(*) FILTER (WHERE status = 'Present') AS presents,
            COUNT(*) FILTER (WHERE status = 'Absent')  AS absences,
            COUNT(*) FILTER (WHERE status = 'Retard')  AS lates,
            COUNT(*)                                   AS total
        FROM attendance
        WHERE student_id = %s
        GROUP BY month
        ORDER BY month DESC
        LIMIT 12
        """,
        (student_id,),
    )
    return [
        {
            "month":    r[0],
            "presents": r[1],
            "absences": r[2],
            "lates":    r[3],
            "total":    r[4],
            "rate":     round(r[1] / r[4] * 100, 1) if r[4] else 0.0,
        }
        for r in cursor.fetchall()
    ]


def get_recovery_resources(student_id: int) -> dict:
    """Return personalised learning recommendations based on recent absences."""
    cursor.execute(
        """
        SELECT date, status FROM attendance
        WHERE student_id = %s AND status = 'Absent'
        ORDER BY date DESC LIMIT 10
        """,
        (student_id,),
    )
    absences = [{"date": str(r[0])} for r in cursor.fetchall()]

    cursor.execute("SELECT category FROM students WHERE id = %s", (student_id,))
    row = cursor.fetchone()
    category = row[0] if row else "DAI"

    resources = _resources_for_category(category)
    return {
        "recent_absences": len(absences),
        "resources":       resources,
        "message":         _recovery_message(len(absences)),
    }


# ── private helpers ───────────────────────────────────────────────────────────

def _calculate_streak(present_dates: list) -> int:
    from datetime import date, timedelta
    if not present_dates:
        return 0
    streak = 0
    today = date.today()
    for i, d in enumerate(present_dates):
        expected = today - timedelta(days=i)
        if d == expected:
            streak += 1
        else:
            break
    return streak


def _resources_for_category(category: str) -> list[dict]:
    base = {
        "DAI": [
            {"title": "Python Programming Fundamentals",    "url": "https://docs.python.org/3/tutorial/", "type": "documentation"},
            {"title": "SQL & Database Design",              "url": "https://www.postgresql.org/docs/",    "type": "documentation"},
            {"title": "Web Development (MDN)",              "url": "https://developer.mozilla.org/",      "type": "documentation"},
            {"title": "Algorithms & Data Structures",       "url": "https://visualgo.net/",               "type": "interactive"},
            {"title": "Git Version Control",                "url": "https://learngitbranching.js.org/",   "type": "interactive"},
        ],
        "PME": [
            {"title": "Business Management Essentials",     "url": "https://www.coursera.org/",           "type": "course"},
            {"title": "Financial Accounting Basics",        "url": "https://www.khanacademy.org/",        "type": "course"},
            {"title": "Marketing Fundamentals",             "url": "https://www.hubspot.com/resources/",  "type": "article"},
            {"title": "Project Management (PMI)",           "url": "https://www.pmi.org/learning/",       "type": "documentation"},
            {"title": "Business English",                   "url": "https://www.bbc.co.uk/learningenglish/", "type": "interactive"},
        ],
    }
    return base.get(category.upper(), base["DAI"])


def _recovery_message(absence_count: int) -> str:
    if absence_count == 0:
        return "Great attendance! Keep it up."
    if absence_count <= 2:
        return "You missed a few sessions. Review the resources below to catch up."
    if absence_count <= 5:
        return "You have several absences. We recommend following the resources below regularly."
    return "Your attendance needs urgent attention. Please consult your professor and review all resources."

from fastapi import APIRouter, Depends, HTTPException
from database import cursor, conn
from middleware.auth_middleware import require_admin

router = APIRouter()


@router.get("/attendance")
def get_attendance():
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, student_id, date, time, status, session_id
        FROM attendance
        ORDER BY id DESC
        """
    )
    rows = cur.fetchall()
    cur.close()
    return {
        "attendance": [
            {
                "id":         r[0],
                "student_id": r[1],
                "date":       str(r[2]),
                "time":       str(r[3]),
                "status":     r[4],
                "session_id": r[5],
            }
            for r in rows
        ]
    }


@router.delete("/attendance/reset")
def reset_attendance(_=Depends(require_admin)):
    """
    Delete ALL attendance records and their justifications.
    Also resets session_instances status to 'scheduled' for future sessions.
    Use only when you need a clean state.
    """
    cur = conn.cursor()
    cur.execute("DELETE FROM justifications")
    cur.execute("DELETE FROM attendance")
    # Re-open sessions that were auto-closed but are in the future or today
    cur.execute("""
        UPDATE session_instances
        SET status = 'scheduled'
        WHERE status = 'closed'
          AND (
               session_date > CURRENT_DATE
            OR (session_date = CURRENT_DATE AND end_time > CURRENT_TIME)
          )
    """)
    cur.close()
    return {"message": "Attendance data reset successfully. All records cleared."}

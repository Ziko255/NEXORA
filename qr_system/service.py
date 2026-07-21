import secrets
import io
from datetime import datetime, timedelta
from database import cursor

try:
    import qrcode
    from PIL import Image
    QR_AVAILABLE = True
except ImportError:
    QR_AVAILABLE = False

QR_TOKEN_EXPIRY_MINUTES = 15


# ── token management ─────────────────────────────────────────────────────────

def generate_token(student_id: int) -> dict:
    """Invalidate any existing tokens and create a fresh one."""
    cursor.execute(
        "UPDATE qr_tokens SET used=TRUE WHERE student_id=%s AND used=FALSE",
        (student_id,),
    )
    token   = secrets.token_urlsafe(32)
    expires = datetime.utcnow() + timedelta(minutes=QR_TOKEN_EXPIRY_MINUTES)
    cursor.execute(
        """
        INSERT INTO qr_tokens (student_id, token, expires_at)
        VALUES (%s, %s, %s)
        RETURNING id, token, expires_at
        """,
        (student_id, token, expires),
    )
    row = cursor.fetchone()
    return {
        "token_id":   row[0],
        "token":      row[1],
        "expires_at": str(row[2]),
        "student_id": student_id,
    }


def validate_token(token: str) -> dict | None:
    """Check token validity. Does NOT mark it used (scan endpoint does that)."""
    cursor.execute(
        """
        SELECT qt.id, qt.student_id, qt.expires_at,
               s.first_name, s.last_name, s.email, s.category
        FROM qr_tokens qt
        JOIN students s ON s.id = qt.student_id
        WHERE qt.token = %s AND qt.used = FALSE
        """,
        (token,),
    )
    row = cursor.fetchone()
    if not row:
        return None
    if row[2] < datetime.utcnow():
        cursor.execute("UPDATE qr_tokens SET used=TRUE WHERE id=%s", (row[0],))
        return None
    return {
        "token_id":    row[0],
        "student_id":  row[1],
        "expires_at":  str(row[2]),
        "student_name": f"{row[3]} {row[4]}",
        "email":       row[5],
        "category":    row[6],
    }


def scan_and_mark(token: str) -> dict:
    """Validate a QR token and create an attendance record."""
    info = validate_token(token)
    if not info:
        return {"success": False, "message": "Invalid or expired QR token"}

    student_id = info["student_id"]

    # Prevent duplicate attendance for the same day
    cursor.execute(
        "SELECT id FROM attendance WHERE student_id=%s AND date=CURRENT_DATE",
        (student_id,),
    )
    if cursor.fetchone():
        return {"success": False, "message": "Attendance already recorded today"}

    cursor.execute(
        """
        INSERT INTO attendance (student_id, date, time, status)
        VALUES (%s, CURRENT_DATE, CURRENT_TIME, 'Present')
        RETURNING id
        """,
        (student_id,),
    )
    attendance_id = cursor.fetchone()[0]

    cursor.execute(
        "UPDATE qr_tokens SET used=TRUE WHERE id=%s",
        (info["token_id"],),
    )

    return {
        "success":       True,
        "message":       "Attendance marked via QR",
        "attendance_id": attendance_id,
        "student":       info,
    }


# ── QR image generation ───────────────────────────────────────────────────────

def generate_qr_image(student_id: int, base_url: str = "http://localhost:8000") -> bytes | None:
    if not QR_AVAILABLE:
        return None

    token_data = generate_token(student_id)
    scan_url   = f"{base_url}/qr/scan?token={token_data['token']}"

    img = qrcode.make(scan_url)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.read()


def get_active_token(student_id: int) -> dict | None:
    cursor.execute(
        """
        SELECT id, token, expires_at
        FROM qr_tokens
        WHERE student_id=%s AND used=FALSE AND expires_at > NOW()
        ORDER BY created_at DESC LIMIT 1
        """,
        (student_id,),
    )
    row = cursor.fetchone()
    if not row:
        return None
    return {"token_id": row[0], "token": row[1], "expires_at": str(row[2])}

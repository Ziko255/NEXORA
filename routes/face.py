from fastapi import APIRouter, UploadFile, File, Form
from database import cursor, conn
from services.face_service import encode_face, compare_faces
from datetime import datetime
import os
import json


def parse_encoding(raw):
    """Parse encoding stored as JSON list or legacy PostgreSQL array string."""
    if isinstance(raw, list):
        return raw
    raw = raw.strip()
    if raw.startswith('['):
        return json.loads(raw)
    # Legacy psycopg2 format: {0.1234,0.5678,...}
    return [float(x) for x in raw.strip('{}').split(',')]

router = APIRouter()

UPLOAD_FOLDER    = "uploads"
FACE_IMG_FOLDER  = os.path.join(UPLOAD_FOLDER, "faces")
_FACE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp']
os.makedirs(FACE_IMG_FOLDER, exist_ok=True)


def _face_image_path(student_id: int):
    """Return (abs_path, url) for the stored face image, or (None, None)."""
    for ext in _FACE_EXTENSIONS:
        p = os.path.join(FACE_IMG_FOLDER, f"face_{student_id}{ext}")
        if os.path.exists(p):
            return p, f"/uploads/faces/face_{student_id}{ext}"
    return None, None


# =========================
# REGISTER FACE
# =========================
@router.post("/register-face")
async def register_face(
    student_id: int = Form(...),
    file: UploadFile = File(...)
):
    try:
        ext = (os.path.splitext(file.filename)[1].lower() or '.jpg')
        img_filename = f"face_{student_id}{ext}"
        face_path    = os.path.join(FACE_IMG_FOLDER, img_filename)

        content = await file.read()
        with open(face_path, "wb") as f:
            f.write(content)

        encoding = encode_face(face_path)
        if encoding is None:
            os.remove(face_path)
            return {"message": "No face detected"}

        # Remove old images with other extensions
        for old_ext in _FACE_EXTENSIONS:
            if old_ext != ext:
                old_p = os.path.join(FACE_IMG_FOLDER, f"face_{student_id}{old_ext}")
                if os.path.exists(old_p):
                    os.remove(old_p)

        # Replace any existing encoding row
        cursor.execute("DELETE FROM face_encodings WHERE student_id = %s", (student_id,))
        cursor.execute("""
            INSERT INTO face_encodings (student_id, encoding)
            VALUES (%s, %s)
        """, (student_id, json.dumps(encoding)))

        return {"message": "Face registered", "image_url": f"/uploads/faces/{img_filename}"}

    except Exception as e:
        return {"error": str(e)}


# =========================
# FACE STATUS
# =========================
@router.get("/face-status/{student_id}")
def get_face_status(student_id: int):
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM face_encodings WHERE student_id = %s", (student_id,))
    count = cur.fetchone()[0]
    cur.close()
    _, image_url = _face_image_path(student_id)
    return {"has_face": count > 0, "image_url": image_url}


# =========================
# DELETE FACE ENCODING
# =========================
@router.delete("/face-encoding/{student_id}")
def delete_face_encoding(student_id: int):
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM face_encodings WHERE student_id = %s RETURNING student_id",
        (student_id,)
    )
    deleted = bool(cur.fetchone())
    cur.close()

    img_path, _ = _face_image_path(student_id)
    if img_path:
        os.remove(img_path)

    return {"message": "Face deleted" if deleted else "No encoding found", "deleted": deleted}


# =========================
# FACE COUNT (for stats)
# =========================
@router.get("/face-count")
def face_count():
    cur = conn.cursor()
    cur.execute("SELECT COUNT(DISTINCT student_id) FROM face_encodings")
    count = cur.fetchone()[0]
    cur.close()
    return {"count": count}


# =========================
# FACE ENROLLED IDS (batch — avoids N+1 calls)
# =========================
@router.get("/face-enrolled-ids")
def face_enrolled_ids():
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT student_id FROM face_encodings")
    ids = [row[0] for row in cur.fetchall()]
    cur.close()
    return {"enrolled_ids": ids}


# =========================
# SCAN FACE
# =========================
@router.post("/scan-face")
async def scan_face(file: UploadFile = File(...)):

    try:
        file_path = os.path.join(UPLOAD_FOLDER, file.filename)

        with open(file_path, "wb") as f:
            f.write(await file.read())

        unknown_encoding = encode_face(file_path)

        if unknown_encoding is None:
            return {"message": "No face detected"}

        cursor.execute("""
            SELECT student_id, encoding
            FROM face_encodings
        """)

        faces = cursor.fetchall()

    except Exception as e:
        conn.rollback()
        return {"error": str(e)}

    best_match = None
    best_distance = 999

    for student_id, known_encoding in faces:

        distance = compare_faces(
            parse_encoding(known_encoding),
            unknown_encoding
        )

        if distance < best_distance:
            best_distance = distance
            best_match = student_id

    # =========================
    # THRESHOLD (recognition)
    # =========================
    if best_distance < 0.6:

        try:
            # ── Vacation check ──────────────────────────────────
            from vacations.service import get_current_vacation
            vac = get_current_vacation()
            if vac:
                return {
                    "message":    f"Aucune présence n'est enregistrée pendant les vacances ({vac['title']}).",
                    "student_id": best_match,
                    "vacation":   True,
                }

            # ── Session-aware logic ──────────────────────────────
            # Find student's class
            cursor.execute(
                "SELECT class_id FROM students WHERE id = %s", (best_match,)
            )
            class_row = cursor.fetchone()
            class_id  = class_row[0] if class_row else None

            session_id = None
            status     = "Present"

            if class_id:
                cursor.execute("""
                    SELECT id, start_time, late_threshold_minutes
                    FROM session_instances
                    WHERE class_id    = %s
                      AND session_date = CURRENT_DATE
                      AND start_time  <= CURRENT_TIME
                      AND end_time    >  CURRENT_TIME
                      AND status IN ('scheduled','active')
                    ORDER BY start_time
                    LIMIT 1
                """, (class_id,))
                sess = cursor.fetchone()

                if sess:
                    session_id, sess_start, threshold = sess

                    # Duplicate check: one scan per student per session
                    cursor.execute(
                        "SELECT id FROM attendance WHERE student_id=%s AND session_id=%s",
                        (best_match, session_id)
                    )
                    if cursor.fetchone():
                        return {
                            "message":    "You are already marked present for this session.",
                            "student_id": best_match,
                            "duplicate":  True,
                        }

                    # Late detection
                    now      = datetime.now()
                    base     = "2000-01-01 "
                    dt_start = datetime.strptime(base + str(sess_start)[:5], "%Y-%m-%d %H:%M")
                    dt_scan  = datetime.strptime(base + now.strftime("%H:%M"),  "%Y-%m-%d %H:%M")
                    if (dt_scan - dt_start).total_seconds() / 60 > (threshold or 10):
                        status = "Retard"

            # Session validation: attendance is only allowed during an active session.
            if session_id is None:
                if class_id:
                    return {
                        "message":           "No active session for your class right now. Attendance is only allowed during scheduled sessions.",
                        "student_id":        best_match,
                        "no_active_session": True,
                    }
                else:
                    return {
                        "message":           "No class assigned to your record. Please contact administration.",
                        "student_id":        best_match,
                        "no_active_session": True,
                    }
            # ────────────────────────────────────────────────────

            cursor.execute("""
                INSERT INTO attendance (student_id, date, time, status, session_id)
                VALUES (%s, CURRENT_DATE, CURRENT_TIME, %s, %s)
            """, (best_match, status, session_id))

            conn.commit()

            return {
                "message":    "Attendance marked",
                "student_id": best_match,
                "distance":   best_distance,
                "status":     status,
                "session_id": session_id,
            }

        except Exception as e:
            conn.rollback()
            return {"error": str(e)}

    return {
        "message": "Face not recognized",
        "distance": best_distance
    }

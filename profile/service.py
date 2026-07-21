import os
from database import cursor
from utils.auth import hash_password, verify_password

AVATAR_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "uploads", "avatars"
)
os.makedirs(AVATAR_DIR, exist_ok=True)

ALLOWED_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_SIZE     = 2 * 1024 * 1024  # 2 MB


# ─────────────────────────────────────────────────────────────
# STUDENTS
# ─────────────────────────────────────────────────────────────

def get_student(student_id: int) -> dict | None:
    cursor.execute("""
        SELECT s.id, s.first_name, s.last_name, s.email, s.category,
               COALESCE(s.avatar_url,''), c.id, c.name
        FROM students s
        LEFT JOIN classes c ON s.class_id = c.id
        WHERE s.id = %s
    """, (student_id,))
    row = cursor.fetchone()
    if not row:
        return None
    return {
        "id":         row[0],
        "first_name": row[1], "last_name": row[2],
        "fullname":   f"{row[1]} {row[2]}",
        "email":      row[3], "category":  row[4],
        "avatar_url": row[5], "class_id":  row[6], "class_name": row[7],
    }


def update_student(student_id: int, data: dict) -> dict | None:
    fields, values = [], []
    for f in ["first_name", "last_name", "email"]:
        if f in data:
            fields.append(f"{f} = %s")
            values.append(data[f])
    if not fields:
        return get_student(student_id)
    values.append(student_id)
    cursor.execute(f"UPDATE students SET {', '.join(fields)} WHERE id = %s", values)
    return get_student(student_id)


def change_student_password(student_id: int, current_pw: str, new_pw: str) -> bool:
    cursor.execute(
        "SELECT password FROM students WHERE id = %s",
        (student_id,)
    )
    row = cursor.fetchone()
    if not row:
        return False
    stored = row[0] or ''
    # Accept plain-text (legacy) or bcrypt
    ok = (current_pw == stored)
    if not ok:
        try: ok = verify_password(current_pw, stored)
        except Exception: pass
    if not ok:
        return False
    cursor.execute(
        "UPDATE students SET password = %s WHERE id = %s",
        (new_pw, student_id)
    )
    return True


def save_student_avatar(student_id: int, filename: str, content: bytes) -> str:
    ext  = os.path.splitext(filename)[1].lower()
    name = f"student_{student_id}{ext}"
    path = os.path.join(AVATAR_DIR, name)
    with open(path, "wb") as fh:
        fh.write(content)
    url = f"/uploads/avatars/{name}"
    cursor.execute(
        "UPDATE students SET avatar_url = %s WHERE id = %s",
        (url, student_id)
    )
    return url


# ─────────────────────────────────────────────────────────────
# PROFESSORS
# ─────────────────────────────────────────────────────────────

def get_professor(prof_id: int) -> dict | None:
    cursor.execute("""
        SELECT id, first_name, last_name, email, department, specialty,
               COALESCE(avatar_url,'')
        FROM professors WHERE id = %s
    """, (prof_id,))
    row = cursor.fetchone()
    if not row:
        return None
    return {
        "id":         row[0],
        "first_name": row[1], "last_name":  row[2],
        "fullname":   f"{row[1]} {row[2]}",
        "email":      row[3], "department": row[4],
        "specialty":  row[5], "avatar_url": row[6],
    }


def update_professor(prof_id: int, data: dict) -> dict | None:
    fields, values = [], []
    for f in ["first_name", "last_name", "email", "specialty"]:
        if f in data:
            fields.append(f"{f} = %s")
            values.append(data[f])
    if not fields:
        return get_professor(prof_id)
    values.append(prof_id)
    cursor.execute(f"UPDATE professors SET {', '.join(fields)} WHERE id = %s", values)
    return get_professor(prof_id)


def change_professor_password(prof_id: int, current_pw: str, new_pw: str) -> bool:
    cursor.execute(
        "SELECT password_hash FROM professors WHERE id = %s",
        (prof_id,)
    )
    row = cursor.fetchone()
    if not row:
        return False
    stored = row[0] or ''
    # Accept plain-text (legacy seeds) or bcrypt hashes
    ok = (current_pw == stored)
    if not ok:
        try: ok = verify_password(current_pw, stored)
        except Exception: pass
    if not ok:
        return False
    cursor.execute(
        "UPDATE professors SET password_hash = %s WHERE id = %s",
        (hash_password(new_pw), prof_id)
    )
    return True


def save_professor_avatar(prof_id: int, filename: str, content: bytes) -> str:
    ext  = os.path.splitext(filename)[1].lower()
    name = f"professor_{prof_id}{ext}"
    path = os.path.join(AVATAR_DIR, name)
    with open(path, "wb") as fh:
        fh.write(content)
    url = f"/uploads/avatars/{name}"
    cursor.execute(
        "UPDATE professors SET avatar_url = %s WHERE id = %s",
        (url, prof_id)
    )
    return url

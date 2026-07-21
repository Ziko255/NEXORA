"""
JWT-based auth endpoints for all roles.
Existing /login and /student-login routes are UNCHANGED.
These new endpoints return Bearer tokens for the extended API.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from database import cursor
from utils.auth import create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["JWT Auth"])


class LoginData(BaseModel):
    email:    str
    password: str


@router.post("/admin-login")
def admin_login(data: LoginData):
    """Plain-text check (existing users table) → returns JWT."""
    if not data.email.lower().endswith("@taalim.ma"):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    cursor.execute(
        "SELECT id, email, role FROM users WHERE email=%s AND password=%s",
        (data.email, data.password),
    )
    row = cursor.fetchone()
    if not row:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token({"sub": str(row[0]), "role": row[2] or "admin", "email": row[1]})
    return {
        "access_token": token,
        "token_type":   "bearer",
        "user":         {"id": row[0], "email": row[1], "role": row[2] or "admin"},
    }


@router.post("/student-login")
def student_login_jwt(data: LoginData):
    """Plain-text check (existing students table) → returns JWT."""
    cursor.execute(
        """
        SELECT id, first_name, last_name, email, category, class_id
        FROM students WHERE email=%s AND password=%s
        """,
        (data.email, data.password),
    )
    row = cursor.fetchone()
    if not row:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token({
        "sub":      str(row[0]),
        "role":     "student",
        "email":    row[3],
        "category": row[4],
    })
    return {
        "access_token": token,
        "token_type":   "bearer",
        "student": {
            "id":       row[0],
            "fullname": f"{row[1]} {row[2]}",
            "email":    row[3],
            "category": row[4],
            "class_id": row[5],
            "role":     "student",
        },
    }


@router.post("/professor-login")
def professor_login_jwt(data: LoginData):
    """Bcrypt check (professors table) → returns JWT."""
    if not data.email.lower().endswith("@taalim.ma"):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    from professor.service import authenticate
    result = authenticate(data.email, data.password)
    if not result:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return result

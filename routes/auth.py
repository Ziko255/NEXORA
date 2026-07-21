from fastapi import APIRouter
from pydantic import BaseModel
from database import cursor

router = APIRouter()


class LoginData(BaseModel):
    email: str
    password: str


# ---- Admin login (checks users table) ----
@router.post("/login")
def login(data: LoginData):
    cursor.execute(
        """
        SELECT * FROM users
        WHERE email=%s AND password=%s
        """,
        (data.email, data.password)
    )

    user = cursor.fetchone()

    if user:
        return {"message": "Login success"}

    return {"message": "Invalid credentials"}


# ---- Student login (checks students table) ----
@router.post("/student-login")
def student_login(data: LoginData):
    cursor.execute(
        """
        SELECT id, first_name, last_name, email, category
        FROM students
        WHERE email=%s AND password=%s
        """,
        (data.email, data.password)
    )

    student = cursor.fetchone()

    if student:
        return {
            "message": "Login success",
            "student": {
                "id":       student[0],
                "fullname": f"{student[1]} {student[2]}",
                "email":    student[3],
                "category": student[4]
            }
        }

    return {"message": "Invalid credentials"}

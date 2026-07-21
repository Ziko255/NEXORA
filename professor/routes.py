from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List
from middleware.auth_middleware import require_role, require_admin, require_professor
import professor.service as svc

router = APIRouter(prefix="/professors", tags=["Professors"])


# ── schemas ───────────────────────────────────────────────────────────────────

class ProfessorLoginData(BaseModel):
    email: str
    password: str


class CreateProfessor(BaseModel):
    first_name: str
    last_name: str
    email: str
    password: str
    department: str
    specialty: Optional[str] = ""
    assigned_classes: Optional[List[str]] = []


class UpdateProfessor(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    password: Optional[str] = None
    department: Optional[str] = None
    specialty: Optional[str] = None
    assigned_classes: Optional[List[str]] = None


# ── auth ──────────────────────────────────────────────────────────────────────

@router.post("/login")
def professor_login(data: ProfessorLoginData):
    if not data.email.lower().endswith("@taalim.ma"):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    result = svc.authenticate(data.email, data.password)
    if not result:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return result


# ── CRUD (admin only) ─────────────────────────────────────────────────────────

@router.get("")
def list_professors(_=Depends(require_professor)):
    return {"professors": svc.get_all()}


@router.post("", status_code=201)
def create_professor(data: CreateProfessor, _=Depends(require_admin)):
    try:
        prof = svc.create(data.dict())
        return {"message": "Professor created", "professor": prof}
    except ValueError as e:
        if str(e) == "email_exists":
            raise HTTPException(status_code=400, detail="Cette adresse email est déjà utilisée par un autre professeur.")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{professor_id}")
def get_professor(professor_id: int, _=Depends(require_professor)):
    prof = svc.get_by_id(professor_id)
    if not prof:
        raise HTTPException(status_code=404, detail="Professor not found")
    return prof


@router.put("/{professor_id}")
def update_professor(professor_id: int, data: UpdateProfessor, _=Depends(require_admin)):
    try:
        prof = svc.update(professor_id, {k: v for k, v in data.dict().items() if v is not None})
        if not prof:
            raise HTTPException(status_code=404, detail="Professor not found")
        return {"message": "Updated", "professor": prof}
    except HTTPException:
        raise
    except ValueError as e:
        if str(e) == "email_exists":
            raise HTTPException(status_code=400, detail="Cette adresse email est déjà utilisée par un autre professeur.")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{professor_id}")
def delete_professor(professor_id: int, _=Depends(require_admin)):
    if not svc.delete(professor_id):
        raise HTTPException(status_code=404, detail="Professor not found")
    return {"message": "Professor deleted"}


# ── class management ──────────────────────────────────────────────────────────

@router.get("/{professor_id}/classes")
def get_classes(professor_id: int, _=Depends(require_professor)):
    return {"classes": svc.get_assigned_classes(professor_id)}


@router.get("/{professor_id}/classes/{class_name}/students")
def get_students(professor_id: int, class_name: str, _=Depends(require_professor)):
    return {"students": svc.get_class_students(professor_id, class_name)}


@router.get("/{professor_id}/classes/{class_name}/student-stats")
def get_student_stats(professor_id: int, class_name: str, _=Depends(require_professor)):
    """Per-student attendance aggregation with virtual absences for unclosed sessions."""
    return {"students": svc.get_class_student_stats(professor_id, class_name)}


@router.get("/{professor_id}/classes/{class_name}/attendance")
def get_attendance(
    professor_id: int,
    class_name: str,
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    _=Depends(require_professor),
):
    return {
        "attendance": svc.get_class_attendance(professor_id, class_name, date_from, date_to)
    }

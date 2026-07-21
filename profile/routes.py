import os
from fastapi import APIRouter, HTTPException, UploadFile, File, Depends
from fastapi.staticfiles import StaticFiles
from middleware.auth_middleware import get_current_user
import profile.service as svc

router = APIRouter(prefix="/profile", tags=["Profile Management"])


# ─────────────────────────────────────────────────────────────
# STUDENT PROFILE
# ─────────────────────────────────────────────────────────────

@router.get("/student/{student_id}")
def get_student_profile(student_id: int):
    p = svc.get_student(student_id)
    if not p:
        raise HTTPException(404, "Student not found")
    return {"profile": p}


@router.put("/student/{student_id}")
def update_student_profile(student_id: int, data: dict, user=Depends(get_current_user)):
    if user.get("role") == "student" and int(user["sub"]) != student_id:
        raise HTTPException(403, "Cannot modify another student's profile")
    p = svc.update_student(student_id, data)
    if not p:
        raise HTTPException(404, "Student not found")
    return {"profile": p}


@router.post("/student/{student_id}/password")
def change_student_password(student_id: int, data: dict, user=Depends(get_current_user)):
    if user.get("role") == "student" and int(user["sub"]) != student_id:
        raise HTTPException(403, "Access denied")
    ok = svc.change_student_password(
        student_id, data["current_password"], data["new_password"]
    )
    if not ok:
        raise HTTPException(400, "Current password is incorrect")
    return {"message": "Password updated successfully"}


@router.post("/student/{student_id}/avatar")
async def upload_student_avatar(
    student_id: int,
    file: UploadFile = File(...),
    user=Depends(get_current_user),
):
    if user.get("role") == "student" and int(user["sub"]) != student_id:
        raise HTTPException(403, "Access denied")
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in svc.ALLOWED_EXTS:
        raise HTTPException(400, "Only JPEG / PNG / WebP images are allowed")
    content = await file.read()
    if len(content) > svc.MAX_SIZE:
        raise HTTPException(400, "File exceeds the 2 MB limit")
    url = svc.save_student_avatar(student_id, file.filename, content)
    return {"avatar_url": url}


# ─────────────────────────────────────────────────────────────
# PROFESSOR PROFILE
# ─────────────────────────────────────────────────────────────

@router.get("/professor/{prof_id}")
def get_professor_profile(prof_id: int):
    p = svc.get_professor(prof_id)
    if not p:
        raise HTTPException(404, "Professor not found")
    return {"profile": p}


@router.put("/professor/{prof_id}")
def update_professor_profile(prof_id: int, data: dict, user=Depends(get_current_user)):
    if user.get("role") == "professor" and int(user["sub"]) != prof_id:
        raise HTTPException(403, "Cannot modify another professor's profile")
    p = svc.update_professor(prof_id, data)
    if not p:
        raise HTTPException(404, "Professor not found")
    return {"profile": p}


@router.post("/professor/{prof_id}/password")
def change_professor_password(prof_id: int, data: dict, user=Depends(get_current_user)):
    if user.get("role") == "professor" and int(user["sub"]) != prof_id:
        raise HTTPException(403, "Access denied")
    ok = svc.change_professor_password(
        prof_id, data["current_password"], data["new_password"]
    )
    if not ok:
        raise HTTPException(400, "Current password is incorrect")
    return {"message": "Password updated successfully"}


@router.post("/professor/{prof_id}/avatar")
async def upload_professor_avatar(
    prof_id: int,
    file: UploadFile = File(...),
    user=Depends(get_current_user),
):
    if user.get("role") == "professor" and int(user["sub"]) != prof_id:
        raise HTTPException(403, "Access denied")
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in svc.ALLOWED_EXTS:
        raise HTTPException(400, "Only JPEG / PNG / WebP images are allowed")
    content = await file.read()
    if len(content) > svc.MAX_SIZE:
        raise HTTPException(400, "File exceeds the 2 MB limit")
    url = svc.save_professor_avatar(prof_id, file.filename, content)
    return {"avatar_url": url}

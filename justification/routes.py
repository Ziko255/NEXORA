import os
from fastapi import APIRouter, HTTPException, Form, UploadFile, File, Query, Depends
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional
from middleware.auth_middleware import require_student, require_professor, security
from utils.file_security import save_upload, BASE_DIR
import justification.service as svc

router = APIRouter(prefix="/justifications", tags=["Justifications"])


class ReviewPayload(BaseModel):
    status:           str            # approved | rejected
    reviewer_id:      int
    reviewer_type:    str            # admin | professor
    reviewer_comment: Optional[str] = None


@router.post("", status_code=201)
async def submit_justification(
    student_id:    int        = Form(...),
    attendance_id: int        = Form(...),
    reason:        str        = Form(...),
    file: Optional[UploadFile] = File(None),
    _=Depends(require_student),
):
    file_name = None
    if file and file.filename:
        file_name = await save_upload(file, "justification_files", kind="document")

    result = svc.create(student_id, attendance_id, reason, file_name)
    return {"message": "Justification submitted", "justification": result}


@router.get("/student/{student_id}")
def student_justifications(student_id: int, _=Depends(require_student)):
    return {"justifications": svc.get_by_student(student_id)}


@router.get("")
def all_justifications(
    status: Optional[str] = Query(None, regex="^(pending|approved|rejected)$"),
    _=Depends(require_professor),
):
    return {"justifications": svc.get_all(status)}


@router.get("/session/{session_id}")
def session_justifications(session_id: int, _=Depends(require_professor)):
    return {"justifications": svc.get_by_session(session_id)}


@router.get("/{justification_id}")
def get_justification(justification_id: int, _=Depends(require_professor)):
    j = svc.get_by_id(justification_id)
    if not j:
        raise HTTPException(status_code=404, detail="Justification not found")
    return j


@router.put("/{justification_id}/status")
def review_justification(
    justification_id: int,
    data: ReviewPayload,
    _=Depends(require_professor),
):
    if data.status not in {"approved", "rejected"}:
        raise HTTPException(status_code=400, detail="Status must be 'approved' or 'rejected'")
    result = svc.update_status(
        justification_id, data.status, data.reviewer_id, data.reviewer_type,
        data.reviewer_comment
    )
    if not result:
        raise HTTPException(status_code=404, detail="Justification not found")
    return {"message": f"Justification {data.status}", "justification": result}


@router.get("/{justification_id}/file")
def download_file(
    justification_id: int,
    token: Optional[str] = Query(None),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    from utils.auth import decode_token
    raw = (credentials.credentials if credentials else None) or token
    if not raw:
        raise HTTPException(status_code=401, detail="Authorization required")
    payload = decode_token(raw)
    if not payload or payload.get("role") not in {"admin", "professor", "student"}:
        raise HTTPException(status_code=403, detail="Access denied")

    j = svc.get_by_id(justification_id)
    if not j or not j.get("file_path"):
        raise HTTPException(status_code=404, detail="No file attached")
    path = BASE_DIR / "justification_files" / j["file_path"]
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk")
    return FileResponse(str(path))


@router.delete("/{justification_id}")
def delete_justification(justification_id: int, _=Depends(require_professor)):
    if not svc.delete(justification_id):
        raise HTTPException(status_code=404, detail="Justification not found")
    return {"message": "Deleted"}

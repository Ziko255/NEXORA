from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi.responses import Response
from middleware.auth_middleware import require_student, require_professor
import qr_system.service as svc

router = APIRouter(prefix="/qr", tags=["QR Code System"])


@router.post("/generate/{student_id}")
def generate_qr(student_id: int, _=Depends(require_student)):
    return svc.generate_token(student_id)


@router.get("/image/{student_id}")
def qr_image(student_id: int, _=Depends(require_student)):
    img_bytes = svc.generate_qr_image(student_id)
    if img_bytes is None:
        raise HTTPException(
            status_code=501,
            detail="QR image generation unavailable. Install: pip install qrcode[pil]",
        )
    return Response(content=img_bytes, media_type="image/png")


@router.get("/token/{student_id}")
def active_token(student_id: int, _=Depends(require_student)):
    token = svc.get_active_token(student_id)
    if not token:
        raise HTTPException(status_code=404, detail="No active QR token. Generate a new one.")
    return token


@router.post("/scan")
def scan_qr(token: str = Query(...)):
    """Public endpoint — called when a scanner reads the QR code."""
    result = svc.scan_and_mark(token)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return result


@router.get("/validate")
def validate_qr(token: str = Query(...), _=Depends(require_professor)):
    info = svc.validate_token(token)
    if not info:
        raise HTTPException(status_code=400, detail="Invalid or expired token")
    return {"valid": True, "info": info}

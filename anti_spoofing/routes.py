import os
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from middleware.auth_middleware import require_student
from anti_spoofing.service import full_anti_spoof_check, check_blink
from utils.file_security import save_upload, BASE_DIR

router = APIRouter(prefix="/anti-spoofing", tags=["Anti-Spoofing"])

TEMP_DIR = "uploads"


@router.post("/check")
async def liveness_check(
    file: UploadFile = File(...),
    _=Depends(require_student),
):
    """Single-image anti-spoofing check before face scan."""
    filename = await save_upload(file, TEMP_DIR, kind="image")
    image_path = str(BASE_DIR / TEMP_DIR / filename)

    try:
        result = full_anti_spoof_check(image_path)
    finally:
        if os.path.exists(image_path):
            os.remove(image_path)

    if not result["passed"]:
        raise HTTPException(status_code=400, detail=result)

    return result


@router.post("/check-blink")
async def blink_check(
    files: list[UploadFile] = File(...),
    _=Depends(require_student),
):
    """Multi-frame blink detection. Send 5-10 sequential frames."""
    if len(files) < 3:
        raise HTTPException(status_code=400, detail="Send at least 3 frames")

    saved_paths = []
    try:
        for f in files:
            fname = await save_upload(f, TEMP_DIR, kind="image")
            saved_paths.append(str(BASE_DIR / TEMP_DIR / fname))

        result = check_blink(saved_paths)
    finally:
        for p in saved_paths:
            if os.path.exists(p):
                os.remove(p)

    return result

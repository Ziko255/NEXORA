from fastapi import APIRouter, HTTPException, Query, Depends
from middleware.auth_middleware import require_admin
import vacations.service as svc

router = APIRouter(prefix="/vacations", tags=["Vacation Weeks"])


@router.get("")
def list_vacations():
    return {"vacations": svc.list_vacation_weeks()}


@router.get("/current")
def current_vacation():
    return {"vacation": svc.get_current_vacation()}


@router.get("/check")
def check_vacation(date: str = Query(...)):
    vac = svc.get_vacation_for_date(date)
    return {"is_vacation": vac is not None, "vacation": vac}


@router.post("")
def create_vacation(data: dict, _=Depends(require_admin)):
    if not data.get("title") or not data.get("start_date") or not data.get("end_date"):
        raise HTTPException(400, "title, start_date and end_date are required")
    if data["start_date"] > data["end_date"]:
        raise HTTPException(400, "start_date must be before end_date")
    vac = svc.create_vacation_week(data)
    return {"vacation": vac}


@router.delete("/{vid}")
def delete_vacation(vid: int, _=Depends(require_admin)):
    if not svc.delete_vacation_week(vid):
        raise HTTPException(404, "Vacation week not found")
    return {"message": "Vacation week deleted"}

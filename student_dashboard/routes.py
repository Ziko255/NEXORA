from fastapi import APIRouter, HTTPException, Query, Depends
from middleware.auth_middleware import require_student
import student_dashboard.service as svc

router = APIRouter(prefix="/student", tags=["Student Dashboard"])


@router.get("/{student_id}/dashboard")
def dashboard(student_id: int, _=Depends(require_student)):
    data = svc.get_dashboard(student_id)
    if not data:
        raise HTTPException(status_code=404, detail="Student not found")
    return data


@router.get("/{student_id}/attendance-history")
def attendance_history(
    student_id: int,
    page:  int = Query(1,  ge=1),
    limit: int = Query(20, ge=1, le=100),
    _=Depends(require_student),
):
    return svc.get_attendance_history(student_id, page, limit)


@router.get("/{student_id}/monthly-stats")
def monthly_stats(student_id: int, _=Depends(require_student)):
    return {"monthly": svc.get_monthly_stats(student_id)}


@router.get("/{student_id}/risk")
def risk_analysis(student_id: int, _=Depends(require_student)):
    from services.risk_service import calculate_risk_level
    return calculate_risk_level(student_id)


@router.get("/{student_id}/resources")
def recovery_resources(student_id: int, _=Depends(require_student)):
    return svc.get_recovery_resources(student_id)

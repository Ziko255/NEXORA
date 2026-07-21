from fastapi import APIRouter, HTTPException, Query, Depends
from typing import Optional
from middleware.auth_middleware import require_professor, require_admin
import analytics.service as svc

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/admin-dashboard")
def admin_dashboard(_=Depends(require_admin)):
    """Single endpoint for the admin dashboard — KPIs, per-class stats, today's sessions."""
    return svc.admin_dashboard()


@router.get("/global")
def global_overview(_=Depends(require_professor)):
    return svc.global_overview()


@router.get("/class/{class_name}")
def class_analytics(class_name: str, _=Depends(require_professor)):
    data = svc.class_analytics(class_name)
    if not data:
        raise HTTPException(status_code=404, detail=f"Class '{class_name}' not found")
    return data


@router.get("/department/{department}")
def department_analytics(department: str, _=Depends(require_professor)):
    if department.upper() not in {"DAI", "PME"}:
        raise HTTPException(status_code=400, detail="Department must be DAI or PME")
    return svc.department_analytics(department)


@router.get("/professor/{professor_id}")
def professor_analytics(professor_id: int, _=Depends(require_professor)):
    data = svc.professor_analytics(professor_id)
    if not data:
        raise HTTPException(status_code=404, detail="Professor not found")
    return data


@router.get("/trends/{class_name}")
def attendance_trends(
    class_name: str,
    days: int = Query(30, ge=7, le=365),
    _=Depends(require_professor),
):
    return {"trends": svc.attendance_trends(class_name, days)}


@router.get("/top-students")
def top_students(
    class_name: Optional[str] = Query(None),
    limit: int = Query(10, ge=1, le=50),
    _=Depends(require_professor),
):
    return {"students": svc.top_students(class_name, limit)}

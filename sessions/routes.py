from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from middleware.auth_middleware import require_admin, require_professor, get_current_user
from utils.auth import decode_token
import sessions.service as svc

# Optional bearer — does not reject requests that carry no token
_security_opt = HTTPBearer(auto_error=False)

router = APIRouter(prefix="/sessions", tags=["Session System"])


# ─────────────────────────────────────────────────────────────
# PUBLIC LOOKUP LISTS (no auth — used by admin pages with legacy auth)
# ─────────────────────────────────────────────────────────────

@router.get("/professors-list")
def list_professors_public():
    """All professors — no JWT required (used by admin timetable page)."""
    from database import conn
    cur = conn.cursor()
    cur.execute("""
        SELECT id, first_name, last_name,
               CONCAT(first_name,' ',last_name) AS fullname,
               department, COALESCE(specialty,'') AS specialty
        FROM professors ORDER BY last_name
    """)
    cols = ["id","first_name","last_name","fullname","department","specialty"]
    rows = cur.fetchall()
    cur.close()
    return {"professors": [dict(zip(cols, r)) for r in rows]}


@router.get("/classes-list")
def list_classes_public():
    """The 4 standard BTS classes — no JWT required."""
    from database import conn
    cur = conn.cursor()
    cur.execute("""
        SELECT id, name, department, year FROM classes
        WHERE name IN ('DAI1','DAI2','PME1','PME2')
        ORDER BY name
    """)
    cols = ["id","name","department","year"]
    rows = cur.fetchall()
    if not rows:
        cur.execute("SELECT id, name, department, year FROM classes ORDER BY name")
        rows = cur.fetchall()
    cur.close()
    return {"classes": [dict(zip(cols, r)) for r in rows]}


# ─────────────────────────────────────────────────────────────
# SUBJECTS
# ─────────────────────────────────────────────────────────────

@router.get("/subjects")
def list_subjects(
    department:   str = Query(None),
    class_id:     int = Query(None),
    professor_id: int = Query(None),
):
    return {"subjects": svc.list_subjects(department, class_id, professor_id)}


@router.get("/subjects/{sid}")
def get_subject(sid: int):
    subj = svc.get_subject(sid)
    if not subj:
        raise HTTPException(404, "Subject not found")
    return {"subject": subj}


@router.post("/subjects")
def create_subject(data: dict, _=Depends(require_admin)):
    subj = svc.create_subject(data)
    return {"subject": subj}


@router.put("/subjects/{sid}")
def update_subject(sid: int, data: dict, _=Depends(require_admin)):
    subj = svc.update_subject(sid, data)
    if not subj:
        raise HTTPException(404, "Subject not found")
    return {"subject": subj}


@router.delete("/subjects/{sid}")
def delete_subject(sid: int, _=Depends(require_admin)):
    if not svc.delete_subject(sid):
        raise HTTPException(404, "Subject not found")
    return {"message": "Subject deleted"}


# ─────────────────────────────────────────────────────────────
# SCHEDULE SLOTS
# ─────────────────────────────────────────────────────────────

@router.get("/schedule")
def list_slots(
    class_id:     int = Query(None),
    professor_id: int = Query(None),
    day_of_week:  int = Query(None),
):
    return {"slots": svc.list_slots(class_id, professor_id, day_of_week)}


@router.post("/schedule")
def create_slot(data: dict, _=Depends(require_admin)):
    if svc.check_slot_conflict(
        data["class_id"], data["day_of_week"],
        data["start_time"], data["end_time"]
    ):
        raise HTTPException(
            409,
            "Schedule conflict: another slot overlaps this time for the same class"
        )
    slot = svc.create_slot(data)
    return {"slot": slot}


@router.put("/schedule/{slot_id}")
def update_slot(slot_id: int, data: dict, _=Depends(require_admin)):
    existing = svc.get_slot(slot_id)
    if not existing:
        raise HTTPException(404, "Slot not found")
    c  = data.get("class_id",    existing["class_id"])
    d  = data.get("day_of_week", existing["day_of_week"])
    st = data.get("start_time",  existing["start_time"])
    et = data.get("end_time",    existing["end_time"])
    if svc.check_slot_conflict(c, d, st, et, exclude_id=slot_id):
        raise HTTPException(409, "Schedule conflict detected")
    slot = svc.update_slot(slot_id, data)
    return {"slot": slot}


@router.delete("/schedule/{slot_id}")
def delete_slot(slot_id: int, _=Depends(require_admin)):
    if not svc.delete_slot(slot_id):
        raise HTTPException(404, "Slot not found")
    return {"message": "Slot deleted"}


# ─────────────────────────────────────────────────────────────
# SESSION INSTANCES
# ─────────────────────────────────────────────────────────────

@router.get("/instances")
def list_instances(
    class_id:     int = Query(None),
    professor_id: int = Query(None),
    subject_id:   int = Query(None),
    date_from:    str = Query(None),
    date_to:      str = Query(None),
    status:       str = Query(None),
    session_type: str = Query(None),
    credentials: HTTPAuthorizationCredentials = Depends(_security_opt),
):
    # Enforce: professors can only see their own sessions — override any supplied professor_id
    if credentials:
        payload = decode_token(credentials.credentials)
        if payload and payload.get("role") == "professor":
            professor_id = int(payload["sub"])
    return {"sessions": svc.list_instances(
        class_id, professor_id, subject_id, date_from, date_to, status, session_type
    )}


@router.get("/today-overview")
def today_sessions_overview():
    """Today's sessions with live attendance counts — used by admin attendance dashboard."""
    return {"sessions": svc.get_today_sessions_overview()}


@router.get("/instances/current")
def current_session(
    class_id:     int = Query(None),
    professor_id: int = Query(None),
):
    sess = svc.get_current_session(class_id, professor_id)
    return {"session": sess}


@router.get("/instances/{sid}")
def get_instance(sid: int):
    inst = svc.get_instance(sid)
    if not inst:
        raise HTTPException(404, "Session not found")
    return {"session": inst}


@router.post("/instances")
def create_instance(data: dict, user=Depends(get_current_user)):
    if user.get("role") == "professor":
        data["professor_id"] = int(user["sub"])
        data.setdefault("session_type", "makeup")

    # Block session creation during vacation weeks
    from vacations.service import get_vacation_for_date
    vac = get_vacation_for_date(data.get("session_date", ""))
    if vac:
        raise HTTPException(
            400,
            f"Impossible de créer une séance pendant une semaine de vacances ({vac['title']})"
        )

    professor_id = data.get("professor_id")

    # Check class-level overlap
    if svc.check_instance_conflict(
        data["class_id"], data["session_date"],
        data["start_time"], data["end_time"],
    ):
        raise HTTPException(400, "La classe possède déjà une séance pendant cette période")

    # Check professor-level overlap
    if professor_id and svc.check_professor_conflict(
        professor_id, data["session_date"],
        data["start_time"], data["end_time"],
    ):
        raise HTTPException(400, "Le professeur a déjà une séance pendant cette période")

    inst = svc.create_instance(data)
    return {"session": inst}


@router.put("/instances/{sid}")
def update_instance(sid: int, data: dict, user=Depends(get_current_user)):
    existing = svc.get_instance(sid)
    if not existing:
        raise HTTPException(404, "Session not found")

    if user.get("role") == "professor":
        if existing.get("professor_id") != int(user["sub"]):
            raise HTTPException(403, "Accès refusé : vous ne pouvez modifier que vos propres séances")

    # Re-check conflicts only when time/date fields change
    if any(k in data for k in ("start_time", "end_time", "session_date", "class_id")):
        check_class    = data.get("class_id",     existing["class_id"])
        check_date     = data.get("session_date", existing["session_date"])
        check_start    = data.get("start_time",   existing["start_time"])
        check_end      = data.get("end_time",     existing["end_time"])
        check_prof     = data.get("professor_id", existing.get("professor_id"))
        # Exclude the originating slot so a session doesn't conflict with itself
        origin_slot_id = existing.get("slot_id")

        if svc.check_instance_conflict(check_class, check_date, check_start, check_end,
                                        exclude_id=sid, exclude_slot_id=origin_slot_id):
            raise HTTPException(400, "La classe possède déjà une séance pendant cette période")

        if check_prof and svc.check_professor_conflict(check_prof, check_date, check_start, check_end,
                                                        exclude_id=sid, exclude_slot_id=origin_slot_id):
            raise HTTPException(400, "Le professeur a déjà une séance pendant cette période")

    inst = svc.update_instance(sid, data)
    if not inst:
        raise HTTPException(404, "Session not found")
    return {"session": inst}


@router.delete("/instances/{sid}")
def delete_instance(sid: int, user=Depends(get_current_user)):
    inst = svc.get_instance(sid)
    if not inst:
        raise HTTPException(404, "Session introuvable")

    role = user.get("role")
    if role == "professor":
        if inst.get("professor_id") != int(user["sub"]):
            raise HTTPException(403, "Accès refusé : vous ne pouvez supprimer que vos propres séances")
    elif role != "admin":
        raise HTTPException(403, "Accès refusé")

    svc.delete_instance(sid)
    return {"message": "Session supprimée avec succès"}


@router.post("/generate")
def generate_instances(data: dict, _=Depends(require_admin)):
    count = svc.generate_from_schedule(
        data["start_date"], data["end_date"],
        data.get("class_id")
    )
    return {"message": f"{count} session(s) generated successfully"}


# ─────────────────────────────────────────────────────────────
# SESSION ATTENDANCE
# ─────────────────────────────────────────────────────────────

@router.get("/instances/{sid}/attendance")
def session_attendance(sid: int):
    return {"attendance": svc.get_session_attendance(sid)}


@router.get("/instances/{sid}/stats")
def session_class_stats(sid: int):
    inst = svc.get_instance(sid)
    if not inst:
        raise HTTPException(404, "Session not found")
    return {"stats": svc.get_class_session_stats(inst["class_id"])}


# ─────────────────────────────────────────────────────────────
# STUDENT / PROFESSOR ANALYTICS
# ─────────────────────────────────────────────────────────────

@router.get("/student/{student_id}/subjects")
def student_subject_stats(student_id: int):
    return {"stats": svc.get_student_subject_stats(student_id)}


@router.get("/professor/{professor_id}/stats")
def professor_stats(professor_id: int, _=Depends(require_professor)):
    return {"stats": svc.get_professor_stats(professor_id)}


@router.get("/professor/{professor_id}/session-analytics")
def professor_session_analytics(professor_id: int, _=Depends(require_professor)):
    """Per-session attendance analytics for a professor."""
    return {"analytics": svc.get_professor_session_analytics(professor_id)}


# ─────────────────────────────────────────────────────────────
# FULL SESSION ATTENDANCE (all students, absent computed)
# ─────────────────────────────────────────────────────────────

@router.get("/instances/{sid}/full-attendance")
def session_full_attendance(sid: int, _=Depends(require_professor)):
    """Full class list for a session with attendance status; absent students computed."""
    result = svc.get_session_full_attendance(sid)
    if not result:
        raise HTTPException(404, "Session not found")
    return result


# ─────────────────────────────────────────────────────────────
# CLOSE EXPIRED SESSIONS (admin — cron or manual trigger)
# ─────────────────────────────────────────────────────────────

@router.post("/close-expired")
def close_expired_sessions(_=Depends(require_admin)):
    """Close sessions whose end time has passed; auto-mark absent students."""
    result = svc.close_expired_sessions()
    return {
        "message": (
            f"Closed {result['closed_sessions']} session(s), "
            f"marked {result['absent_records']} absence(s)."
        ),
        **result,
    }


@router.post("/instances/{sid}/close")
def close_session_instance(sid: int, _=Depends(require_professor)):
    """Professor closes a specific session and auto-marks absent students."""
    result = svc.close_single_session(sid)
    if result.get("error"):
        raise HTTPException(404, result["error"])
    return {"message": "Session closed", **result}


@router.post("/instances/{sid}/cancel")
def cancel_session_instance(sid: int, data: dict, user=Depends(get_current_user)):
    """Professor or admin cancels a session with an optional reason."""
    role = user.get("role")
    if role not in ("admin", "professor"):
        raise HTTPException(403, "Accès refusé")

    inst = svc.get_instance(sid)
    if not inst:
        raise HTTPException(404, "Session introuvable")

    if role == "professor" and inst.get("professor_id") != int(user["sub"]):
        raise HTTPException(403, "Vous ne pouvez annuler que vos propres séances")

    cancelled_by = f"{role}:{user['sub']}"
    result = svc.cancel_session(sid, data.get("reason", ""), cancelled_by)
    if result.get("error"):
        raise HTTPException(400, result["error"])
    return {"message": "Séance annulée avec succès", **result}


@router.post("/instances/{sid}/restore")
def restore_session_instance(sid: int, user=Depends(get_current_user)):
    """Professor or admin restores a cancelled session back to scheduled."""
    role = user.get("role")
    if role not in ("admin", "professor"):
        raise HTTPException(403, "Accès refusé")

    inst = svc.get_instance(sid)
    if not inst:
        raise HTTPException(404, "Session introuvable")

    if role == "professor" and inst.get("professor_id") != int(user["sub"]):
        raise HTTPException(403, "Vous ne pouvez rétablir que vos propres séances")

    result = svc.restore_session(sid)
    if result.get("error"):
        raise HTTPException(400, result["error"])
    return {"message": "Séance rétablie avec succès", **result}

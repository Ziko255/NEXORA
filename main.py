from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import asyncio
import os

# ── existing routes (UNCHANGED) ───────────────────────────────────────────────
from routes import auth
from routes import students
from routes import face
from routes import attendance
from routes import camera

# ── new routes ────────────────────────────────────────────────────────────────
from routes              import auth_jwt
from professor           import routes as professor_routes
from student_dashboard   import routes as dashboard_routes
from notifications       import routes as notification_routes
from justification       import routes as justification_routes
from qr_system           import routes as qr_routes
from analytics           import routes as analytics_routes
from anti_spoofing       import routes as antispoof_routes

# ── session system & profile (phase 2 extension) ─────────────────────────────
from sessions  import routes as session_routes
from profile   import routes as profile_routes
from vacations import routes as vacation_routes

BASE_DIR      = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR  = os.path.join(BASE_DIR, "..", "frontend")
STATIC_DIR    = os.path.join(FRONTEND_DIR, "static")
TEMPLATES_DIR = os.path.join(FRONTEND_DIR, "templates")

app = FastAPI(
    title="BTS Attendance Platform",
    description="AI-powered educational attendance management API",
    version="2.0.0",
)


async def _auto_close_loop():
    """Background task: close expired sessions and mark absent every 5 minutes."""
    from sessions.service import close_expired_sessions
    while True:
        await asyncio.sleep(300)
        try:
            close_expired_sessions()
        except Exception as e:
            print(f"[auto-close] {e}")


@app.on_event("startup")
async def startup_event():
    """On server start: run DB migrations, then immediately close expired sessions."""
    # DB migrations — idempotent, safe to run every startup
    try:
        from vacations.service import _ensure_table as _ensure_vacation_table
        _ensure_vacation_table()
        print("[startup] vacation_weeks table ready")
    except Exception as e:
        print(f"[startup] vacation table migration error: {e}")

    try:
        from sessions.service import _ensure_cancellation_columns
        _ensure_cancellation_columns()
        print("[startup] session_instances cancellation columns ready")
    except Exception as e:
        print(f"[startup] cancellation columns migration error: {e}")

    # Fix any schedule_slots rows where is_active was never set (NULL → TRUE)
    try:
        from database import conn
        _cur = conn.cursor()
        _cur.execute("UPDATE schedule_slots SET is_active = TRUE WHERE is_active IS NULL")
        _cur.close()
        print("[startup] schedule_slots is_active nulls fixed")
    except Exception as e:
        print(f"[startup] schedule_slots fix error: {e}")

    from sessions.service import close_expired_sessions
    try:
        result = close_expired_sessions()
        print(f"[startup] auto-close: {result}")
    except Exception as e:
        print(f"[startup] auto-close error: {e}")
    asyncio.create_task(_auto_close_loop())

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── existing routers (order preserved) ───────────────────────────────────────
app.include_router(camera.router)
app.include_router(auth.router)
app.include_router(students.router)
app.include_router(face.router)
app.include_router(attendance.router)

# ── new routers ───────────────────────────────────────────────────────────────
app.include_router(auth_jwt.router)
app.include_router(professor_routes.router)
app.include_router(dashboard_routes.router)
app.include_router(notification_routes.router)
app.include_router(justification_routes.router)
app.include_router(qr_routes.router)
app.include_router(analytics_routes.router)
app.include_router(antispoof_routes.router)
app.include_router(session_routes.router)
app.include_router(profile_routes.router)
app.include_router(vacation_routes.router)

# ── static assets ─────────────────────────────────────────────────────────────
app.mount("/static",          StaticFiles(directory=STATIC_DIR),                   name="static")
app.mount("/uploads/avatars", StaticFiles(directory=os.path.join(BASE_DIR, "uploads", "avatars"), html=False), name="avatars")

_faces_dir = os.path.join(BASE_DIR, "uploads", "faces")
os.makedirs(_faces_dir, exist_ok=True)
app.mount("/uploads/faces",   StaticFiles(directory=_faces_dir, html=False), name="faces")

# ── HTML page serving ─────────────────────────────────────────────────────────
@app.get("/")
def home():
    return FileResponse(os.path.join(TEMPLATES_DIR, "login.html"))


@app.get("/{page}.html")
def serve_page(page: str):
    path = os.path.join(TEMPLATES_DIR, f"{page}.html")
    if os.path.exists(path):
        return FileResponse(path)
    return {"error": "Page not found"}

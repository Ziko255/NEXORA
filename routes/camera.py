# routes/camera.py
import cv2
from fastapi import APIRouter
from services.face_service import encode_face, compare_faces
from database import cursor

router = APIRouter()

@router.post("/camera-scan")
def camera_scan():
    cam = cv2.VideoCapture(0)  # 0 = default camera
    ret, frame = cam.read()
    cam.release()

    if not ret:
        return {"message": "Camera not available"}

    cv2.imwrite("temp.jpg", frame)

    encoding = encode_face("temp.jpg")
    if encoding is None:
        return {"message": "No face detected"}

    cursor.execute("""
        SELECT s.id, s.first_name || ' ' || s.last_name AS fullname, f.encoding
        FROM students s
        JOIN face_encodings f ON s.id = f.student_id
    """)
    students = cursor.fetchall()

    for stu in students:
        if stu[2] is not None:
            distance = compare_faces(stu[2], encoding)
            if distance < 0.6:  # threshold
                return {"message": "Recognized", "student": stu[1]}

    return {"message": "Unknown face"}

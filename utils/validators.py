import re
from fastapi import HTTPException

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_DOC_TYPES   = {"application/pdf", "image/jpeg", "image/png"}
MAX_IMAGE_SIZE      = 5 * 1024 * 1024   # 5 MB
MAX_DOC_SIZE        = 10 * 1024 * 1024  # 10 MB

STUDENT_EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@taalim\.ma$")
PROF_EMAIL_RE    = re.compile(r"^[a-zA-Z0-9._%+-]+@taalim\.ma$")

VALID_DEPARTMENTS = {"DAI", "PME"}
VALID_CLASSES     = {"DAI1", "DAI2", "PME1", "PME2"}
VALID_ROLES       = {"student", "professor", "admin"}
VALID_STATUSES    = {"pending", "approved", "rejected"}


def validate_prof_email(email: str) -> str:
    if not PROF_EMAIL_RE.match(email):
        raise HTTPException(400, "Professor email must end with @taalim.ma")
    return email.lower()


def validate_student_email(email: str) -> str:
    if not STUDENT_EMAIL_RE.match(email):
        raise HTTPException(400, "Student email must end with @taalim.ma")
    return email.lower()


def validate_department(dept: str) -> str:
    dept = dept.upper()
    if dept not in VALID_DEPARTMENTS:
        raise HTTPException(400, f"Department must be one of {VALID_DEPARTMENTS}")
    return dept


def validate_class_name(name: str) -> str:
    name = name.upper()
    if name not in VALID_CLASSES:
        raise HTTPException(400, f"Class must be one of {VALID_CLASSES}")
    return name


def validate_image_upload(content_type: str, size: int) -> None:
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(415, f"Image must be JPEG, PNG or WebP")
    if size > MAX_IMAGE_SIZE:
        raise HTTPException(413, "Image must be under 5 MB")


def validate_doc_upload(content_type: str, size: int) -> None:
    if content_type not in ALLOWED_DOC_TYPES:
        raise HTTPException(415, "Document must be PDF, JPEG or PNG")
    if size > MAX_DOC_SIZE:
        raise HTTPException(413, "Document must be under 10 MB")

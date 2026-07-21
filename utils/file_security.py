import os
import uuid
import mimetypes
from pathlib import Path
from fastapi import UploadFile, HTTPException

ALLOWED_EXTENSIONS = {
    "image": {".jpg", ".jpeg", ".png", ".webp"},
    "document": {".pdf", ".jpg", ".jpeg", ".png"},
}

BASE_DIR = Path(__file__).resolve().parent.parent


def safe_filename(original: str, prefix: str = "") -> str:
    """Generate a UUID-based filename, keeping the original extension."""
    ext = Path(original).suffix.lower()
    return f"{prefix}{uuid.uuid4().hex}{ext}"


def validate_extension(filename: str, kind: str = "image") -> str:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS.get(kind, set()):
        raise HTTPException(415, f"File type '{ext}' not allowed for {kind}")
    return ext


async def save_upload(file: UploadFile, dest_dir: str, kind: str = "image") -> str:
    """Save an uploaded file safely. Returns the saved filename."""
    validate_extension(file.filename, kind)
    contents = await file.read()

    if kind == "image" and len(contents) > 5 * 1024 * 1024:
        raise HTTPException(413, "Image must be under 5 MB")
    if kind == "document" and len(contents) > 10 * 1024 * 1024:
        raise HTTPException(413, "Document must be under 10 MB")

    save_dir = BASE_DIR / dest_dir
    save_dir.mkdir(parents=True, exist_ok=True)

    filename = safe_filename(file.filename, prefix=f"{kind}_")
    path = save_dir / filename
    path.write_bytes(contents)

    # Reset cursor so the caller can still read the file if needed
    await file.seek(0)
    return filename


def delete_file(dest_dir: str, filename: str) -> None:
    path = BASE_DIR / dest_dir / filename
    if path.exists():
        path.unlink()

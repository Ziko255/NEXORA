"""
Anti-spoofing / liveness detection service.

Implements three lightweight OpenCV-based checks that work with a single image:
  1. Texture analysis  — LBP-inspired variance (real faces are texture-rich)
  2. Blur detection    — Laplacian variance (printed photos are often blurry)
  3. Frequency analysis — high-freq content ratio via DFT

For video-based blink detection, the check_blink() function accepts a list of
frame paths captured in sequence by the client.
"""

import cv2
import numpy as np

TEXTURE_THRESHOLD    = 15.0    # below → likely a flat image / printed photo
BLUR_THRESHOLD       = 80.0    # below → too blurry
HF_RATIO_THRESHOLD   = 0.08    # below → suspicious (too smooth)
EAR_BLINK_THRESHOLD  = 0.25    # Eye Aspect Ratio below this = closed eye
MIN_BLINK_FRAMES     = 1       # minimum closed-eye frames to confirm a blink


def check_liveness(image_path: str) -> dict:
    """
    Single-image liveness check.
    Returns {is_live, confidence, checks, reason}.
    """
    img = cv2.imread(image_path)
    if img is None:
        return _fail("Could not read image")

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    texture_score = _texture_score(gray)
    blur_score    = _blur_score(gray)
    hf_ratio      = _high_freq_ratio(gray)

    checks = {
        "texture_score":  round(texture_score, 2),
        "blur_score":     round(blur_score, 2),
        "hf_ratio":       round(hf_ratio, 4),
        "texture_ok":     texture_score >= TEXTURE_THRESHOLD,
        "blur_ok":        blur_score    >= BLUR_THRESHOLD,
        "frequency_ok":   hf_ratio      >= HF_RATIO_THRESHOLD,
    }

    passed = sum([checks["texture_ok"], checks["blur_ok"], checks["frequency_ok"]])
    confidence = round(passed / 3 * 100, 1)
    is_live    = passed >= 2   # pass at least 2 of 3 checks

    reason = "Liveness checks passed" if is_live else _failure_reason(checks)

    return {
        "is_live":    is_live,
        "confidence": confidence,
        "checks":     checks,
        "reason":     reason,
    }


def check_multiple_faces(image_path: str) -> dict:
    """Reject images with zero or multiple faces (replay / mask attacks)."""
    img = cv2.imread(image_path)
    if img is None:
        return {"ok": False, "face_count": 0, "reason": "Cannot read image"}

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60))

    count = len(faces)
    if count == 0:
        return {"ok": False, "face_count": 0, "reason": "No face detected"}
    if count > 1:
        return {"ok": False, "face_count": count, "reason": f"{count} faces detected — only one allowed"}

    x, y, w, h = faces[0]
    return {"ok": True, "face_count": 1, "bbox": {"x": int(x), "y": int(y), "w": int(w), "h": int(h)}}


def full_anti_spoof_check(image_path: str) -> dict:
    """Combined check: single face + liveness."""
    face_check = check_multiple_faces(image_path)
    if not face_check["ok"]:
        return {
            "passed":    False,
            "reason":    face_check["reason"],
            "face_check": face_check,
            "liveness":  None,
        }

    liveness = check_liveness(image_path)
    return {
        "passed":     liveness["is_live"],
        "reason":     liveness["reason"],
        "face_check": face_check,
        "liveness":   liveness,
    }


def check_blink(frame_paths: list[str]) -> dict:
    """
    Basic blink detection across a sequence of frames.
    Uses Haar eye detection — does NOT require dlib landmarks.
    A blink is inferred when eye region confidence drops between frames.
    """
    eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_eye.xml")
    eye_sizes = []

    for path in frame_paths:
        img  = cv2.imread(path)
        if img is None:
            continue
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        eyes = eye_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)
        eye_sizes.append(len(eyes))

    if not eye_sizes:
        return {"blink_detected": False, "reason": "No frames processed"}

    # A blink: at least one frame where eyes drop from 2 → 0 or 0 → 2
    blink_detected = False
    for i in range(1, len(eye_sizes)):
        if eye_sizes[i - 1] >= 2 and eye_sizes[i] == 0:
            blink_detected = True
            break
        if eye_sizes[i - 1] == 0 and eye_sizes[i] >= 2:
            blink_detected = True
            break

    return {
        "blink_detected": blink_detected,
        "frame_count":    len(eye_sizes),
        "eye_sizes":      eye_sizes,
        "reason":         "Blink detected" if blink_detected else "No blink detected in sequence",
    }


# ── private helpers ───────────────────────────────────────────────────────────

def _texture_score(gray: np.ndarray) -> float:
    """Local variance as a proxy for texture richness."""
    return float(gray.var())


def _blur_score(gray: np.ndarray) -> float:
    """Laplacian variance — higher = sharper image."""
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def _high_freq_ratio(gray: np.ndarray) -> float:
    """Ratio of high-frequency DFT components to total power."""
    dft    = np.fft.fft2(gray.astype(np.float32))
    dft_shift = np.fft.fftshift(dft)
    mag    = np.abs(dft_shift)

    h, w   = gray.shape
    cy, cx = h // 2, w // 2
    radius = min(h, w) // 8   # inner low-freq circle

    Y, X      = np.ogrid[:h, :w]
    mask_low  = (X - cx) ** 2 + (Y - cy) ** 2 <= radius ** 2
    total     = mag.sum() + 1e-8
    high_freq = mag[~mask_low].sum()
    return float(high_freq / total)


def _fail(reason: str) -> dict:
    return {"is_live": False, "confidence": 0.0, "checks": {}, "reason": reason}


def _failure_reason(checks: dict) -> str:
    reasons = []
    if not checks["texture_ok"]:
        reasons.append("insufficient texture (possible printed photo)")
    if not checks["blur_ok"]:
        reasons.append("image too blurry")
    if not checks["frequency_ok"]:
        reasons.append("low frequency content (possible screen replay)")
    return "; ".join(reasons) or "Anti-spoofing check failed"

"""Dentagate core: intraoral photo quality gate + optional MGI grading.

The gate is a calibrated heuristic over five image measurements.  It rejects
blurry, badly lit, badly framed and non-intraoral images (portraits, ID photos,
cartoons, screenshots) before an MGI grade is produced.

Typical use::

    import dentagate

    result = dentagate.check("photo.jpg")          # gate + grade
    result["accepted"]                              # bool
    result["grade"]["advice"]                       # guidance for the MGI grade

    ok, reasons, feats = dentagate.gate("photo.jpg")  # gate only
"""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any, Mapping

import cv2
import numpy as np

from .advice import ADVICE_NOTE, GRADE_ADVICE, GRADE_LABELS

__all__ = [
    "DEFAULTS",
    "REASON_TEXT",
    "THRESHOLDS",
    "load_thresholds",
    "read_bgr",
    "center_square",
    "face_fraction",
    "features",
    "gate",
    "check",
    "analyze_image",
    "check_bytes",
]

_HERE = Path(__file__).resolve().parent
_ASSETS = _HERE / "assets"
_FACE_MODEL = _ASSETS / "face_detection_yunet_2023mar.onnx"

DEFAULTS: dict[str, float] = {
    "sharp_min": 40.0,
    "dark_min": 60.0,
    "clip_max": 0.08,
    "offset_max": 0.12,
    "tissue_min": 0.08,
    "teeth_min": 0.002,
}

REASON_TEXT = {
    "no_teeth": "No teeth or gums detected. Fill the frame with the open mouth and teeth.",
    "blur": "The photo is blurry. Hold the phone steady and tap to focus.",
    "lighting": "Lighting is too dark or too bright. Use even, indirect light.",
    "alignment": "Centre the teeth and gums in the frame.",
}

_FACE_DET = None
_FACE_TRIED = False
_FACE_LOCK = threading.Lock()


def load_thresholds(path: str | Path | None = None) -> dict:
    """Load gate thresholds (bundled calibrated values unless ``path`` is given)."""
    p = Path(path) if path else _ASSETS / "thresholds.json"
    thr = dict(DEFAULTS)
    if p.exists():
        try:
            thr.update(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            pass
    return thr


THRESHOLDS = load_thresholds()


# --------------------------------------------------------------------------- image input
def read_bgr(path: str | Path) -> np.ndarray:
    """Read an image from a path, Unicode-safe on Windows."""
    buf = np.fromfile(str(path), dtype=np.uint8)
    img = cv2.imdecode(buf, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"Could not decode image: {path}")
    return img


def decode_bytes(raw: bytes) -> np.ndarray:
    img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Could not decode image bytes")
    return img


def center_square(img: np.ndarray, size: int) -> np.ndarray:
    """Center-crop to a square, then resize to ``size`` x ``size``."""
    h, w = img.shape[:2]
    s = min(h, w)
    y0, x0 = (h - s) // 2, (w - s) // 2
    img = img[y0:y0 + s, x0:x0 + s]
    interp = cv2.INTER_AREA if s > size else cv2.INTER_CUBIC
    return cv2.resize(img, (size, size), interpolation=interp)


def _as_bgr(image: Any) -> np.ndarray:
    if isinstance(image, np.ndarray):
        if image.ndim == 2:
            return cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
        if image.shape[2] == 4:
            return cv2.cvtColor(image, cv2.COLOR_BGRA2BGR)
        return image
    if isinstance(image, (bytes, bytearray, memoryview)):
        return decode_bytes(bytes(image))
    return read_bgr(image)


# --------------------------------------------------------------------------- features
def _face_detector():
    """YuNet frontal-face detector, loaded once (None if unavailable)."""
    global _FACE_DET, _FACE_TRIED
    if _FACE_TRIED:
        return _FACE_DET
    _FACE_TRIED = True
    try:
        if _FACE_MODEL.exists() and hasattr(cv2, "FaceDetectorYN"):
            _FACE_DET = cv2.FaceDetectorYN.create(str(_FACE_MODEL), "", (320, 320), 0.9, 0.3, 50)
    except Exception:
        _FACE_DET = None
    return _FACE_DET


def face_fraction(bgr: np.ndarray) -> float:
    """Largest frontal-face width as a fraction of image width (0 = no face).

    Portraits, ID/passport photos and selfies contain a big frontal face; real
    intraoral (retractored mouth) photos never do.
    """
    det = _face_detector()
    if det is None:
        return 0.0
    h, w = bgr.shape[:2]
    scale = 480.0 / max(w, 1)
    small = cv2.resize(bgr, (max(1, int(round(w * scale))), max(1, int(round(h * scale)))),
                       interpolation=cv2.INTER_AREA)
    try:
        with _FACE_LOCK:
            det.setInputSize((small.shape[1], small.shape[0]))
            _, faces = det.detect(small)
    except Exception:
        return 0.0
    if faces is None or len(faces) == 0:
        return 0.0
    return float(max(f[2] for f in faces)) / small.shape[1]


def features(image: Any) -> dict:
    """Image measurements used by the gate (same definition as the server)."""
    bgr = _as_bgr(image)
    small = cv2.resize(bgr, (128, 128), interpolation=cv2.INTER_AREA)
    g = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]

    # Rough oral-content heuristic: gums/lips (pink-red) + teeth (bright, low saturation)
    gum = ((h <= 12) | (h >= 168)) & (s >= 35) & (v >= 35)
    teeth = (s <= 80) & (v >= 140) & (g >= 110)
    oral = gum | teeth
    tissue_ratio = float(oral.mean())
    gum_ratio = float(gum.mean())
    teeth_ratio = float(teeth.mean())
    # Cartoon/object cues (calibrated on real intraoral photos).
    cyan_ratio = float((((h >= 85) & (h <= 140)) & (s >= 60) & (v >= 40)).mean())
    b, gr, r = (small[..., 0].astype(np.float32), small[..., 1].astype(np.float32),
                small[..., 2].astype(np.float32))
    rg, yb = r - gr, 0.5 * (r + gr) - b
    colorfulness = float(np.sqrt(rg.std() ** 2 + yb.std() ** 2)
                         + 0.3 * np.sqrt(rg.mean() ** 2 + yb.mean() ** 2))

    if oral.sum() > 50:
        ys, xs = np.nonzero(oral)
        offset = float(np.hypot(xs.mean() - 63.5, ys.mean() - 63.5) / 128)
    else:
        # No clear oral region -> treat as poorly framed / non-oral.
        offset = 0.5
    return {
        "sharp": float(cv2.Laplacian(g, cv2.CV_64F).var()),
        "bright": float(g.mean()),
        "clip": float((g >= 250).mean()),
        "offset": offset,
        "tissue_ratio": tissue_ratio,
        "gum_ratio": gum_ratio,
        "teeth_ratio": teeth_ratio,
        "cyan_ratio": cyan_ratio,
        "colorfulness": colorfulness,
        "face": face_fraction(bgr),
    }


# --------------------------------------------------------------------------- gate
def gate(image: Any, thr: Mapping[str, float] | None = None) -> tuple[bool, list[str], dict]:
    """Run the quality gate.

    Returns ``(accepted, reasons, features)``.  ``reasons`` uses the stable
    codes ``no_teeth``, ``blur``, ``lighting`` and ``alignment``.
    """
    thr = dict(THRESHOLDS if thr is None else thr)
    f = features(image)
    reasons: list[str] = []
    tissue_min = thr.get("tissue_min", DEFAULTS["tissue_min"])
    teeth_min = thr.get("teeth_min", DEFAULTS["teeth_min"])
    tissue_ratio = f.get("tissue_ratio", 0.0)
    teeth_ratio = f.get("teeth_ratio", 0.0)

    # Require oral tissue and some teeth-like content to reduce false accepts
    # (cartoons/objects with pink/red colours but no teeth).
    if tissue_ratio < tissue_min or teeth_ratio < teeth_min:
        reasons.append("no_teeth")

    # Cartoon / portrait / ID-photo false-accept detector.
    if (f.get("colorfulness", 0.0) > 85.0
            or f.get("cyan_ratio", 0.0) > 0.10
            or f.get("tissue_ratio", 1.0) < 0.66
            or f.get("teeth_ratio", 0.0) > 0.65
            or f.get("face", 0.0) >= 0.12
            or f.get("sharp", 0.0) > 3000):
        if "no_teeth" not in reasons:
            reasons.append("no_teeth")

    # Optional data-driven out-of-distribution bounds (disabled in the shipped
    # thresholds, kept for parity with the server).
    fb = thr.get("feature_bounds") or {}
    for k, bounds in fb.items():
        if k not in f or not isinstance(bounds, (list, tuple)) or len(bounds) != 2:
            continue
        lo, hi = float(bounds[0]), float(bounds[1])
        val = float(f[k])
        if val < lo or val > hi:
            if k in ("tissue_ratio", "gum_ratio", "teeth_ratio"):
                if "no_teeth" not in reasons:
                    reasons.append("no_teeth")
            elif k == "sharp" and val < lo and "blur" not in reasons:
                reasons.append("blur")
            elif k in ("bright", "clip") and "lighting" not in reasons:
                reasons.append("lighting")
            elif k == "offset" and "alignment" not in reasons:
                reasons.append("alignment")
            else:
                if "no_teeth" not in reasons:
                    reasons.append("no_teeth")
            break

    if f["sharp"] < thr.get("sharp_min", DEFAULTS["sharp_min"]):
        reasons.append("blur")
    if f["bright"] < thr.get("dark_min", DEFAULTS["dark_min"]) or f["clip"] > thr.get("clip_max", DEFAULTS["clip_max"]):
        reasons.append("lighting")
    if f["offset"] > thr.get("offset_max", DEFAULTS["offset_max"]):
        reasons.append("alignment")

    reasons = list(dict.fromkeys(reasons))  # de-dupe, keep order
    return (not reasons), reasons, f


# --------------------------------------------------------------------------- full check
def check(image: Any, *, grade: bool = True, thr: Mapping[str, float] | None = None) -> dict:
    """Gate an image and, if accepted, predict its MGI grade.

    ``image`` may be a path, raw image bytes, or a BGR ``numpy`` array.  The
    returned dict is the same shape as the ``POST /api/check`` JSON response.
    """
    bgr = _as_bgr(image)
    img = center_square(bgr, 512)
    ok, reasons, f = gate(img, thr)

    out: dict = {
        "accepted": bool(ok),
        "reasons": reasons,
        "message": "" if ok else " ".join(REASON_TEXT.get(r, r) for r in reasons),
        "features": {k: float(v) for k, v in f.items()},
        "thresholds": {k: float(v) for k, v in (thr or THRESHOLDS).items()
                       if isinstance(v, (int, float)) and not isinstance(v, bool)},
        "grade": None,
    }

    if not ok and (f.get("face", 0.0) >= 0.12 or f.get("teeth_ratio", 0.0) > 0.65):
        out["message"] = ("This looks like a portrait, ID photo or screenshot. "
                          "Fill the frame with the open mouth and teeth.")

    if ok and grade:
        from .grader import grade_probs  # lazy: torch is an optional dependency

        probs = grade_probs(img)
        if probs is not None:
            p = np.asarray(probs, dtype=float)
            k = int(p.argmax())
            out["grade"] = {
                "mgi": k,
                "label": GRADE_LABELS[k] if k < len(GRADE_LABELS) else f"MGI {k}",
                "advice": GRADE_ADVICE[k] if k < len(GRADE_ADVICE) else "",
                "advice_note": ADVICE_NOTE,
                "confidence": float(p[k]),
                "probs": [float(x) for x in p],
            }
    return out


def check_bytes(raw: bytes, **kwargs) -> dict:
    """Convenience wrapper for HTTP handlers: ``check_bytes(await request.body())``."""
    return check(raw, **kwargs)


# Backwards-compatible name used by the server.
analyze_image = check

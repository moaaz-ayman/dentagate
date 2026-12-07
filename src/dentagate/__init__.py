"""Dentagate: intraoral photo quality gate and MGI screening helper.

Quick start::

    import dentagate

    result = dentagate.check("photo.jpg")
    if result["accepted"]:
        print(result["grade"]["label"], result["grade"]["advice"])
    else:
        print(result["message"])

Gate-only use (no torch needed)::

    ok, reasons, feats = dentagate.gate("photo.jpg")
"""
from __future__ import annotations

__version__ = "0.1.0"

from .advice import (  # noqa: E402
    ADVICE_NOTE,
    DISCLAIMER,
    GRADE_ADVICE,
    GRADE_LABELS,
    advice_for,
    all_advice,
)
from .core import (  # noqa: E402
    DEFAULTS,
    REASON_TEXT,
    THRESHOLDS,
    analyze_image,
    center_square,
    check,
    check_bytes,
    decode_bytes,
    face_fraction,
    features,
    gate,
    load_thresholds,
    read_bgr,
)
from . import grader  # noqa: E402

__all__ = [
    "__version__",
    "ADVICE_NOTE",
    "DISCLAIMER",
    "GRADE_ADVICE",
    "GRADE_LABELS",
    "DEFAULTS",
    "REASON_TEXT",
    "THRESHOLDS",
    "advice_for",
    "all_advice",
    "analyze_image",
    "center_square",
    "check",
    "check_bytes",
    "decode_bytes",
    "face_fraction",
    "features",
    "gate",
    "grader",
    "load_thresholds",
    "read_bgr",
]

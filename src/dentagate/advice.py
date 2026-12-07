"""User-facing MGI labels and self-care guidance.

These strings are the single source of truth for the Python package, the
``/api/check`` JSON response and the embeddable web widget.
"""
from __future__ import annotations

GRADE_LABELS = ["Healthy", "Mild (localised)", "Mild (whole unit)", "Moderate", "Severe"]

# Practical guidance returned with each MGI grade.
GRADE_ADVICE = [
    "No visible gum inflammation. Keep brushing twice a day with fluoride toothpaste, "
    "clean between the teeth daily, and keep your routine dental check-ups.",
    "Slight inflammation in one or two areas. Brush gently along the gum line twice a "
    "day, clean between the teeth daily, and re-check in about two weeks.",
    "Inflammation along most of the gum line. Brush for two minutes twice a day with a "
    "soft brush, clean between every tooth daily, and see a dentist if it does not "
    "settle within two weeks.",
    "Clear inflammation with redness and swelling. Book a dental appointment for a "
    "professional cleaning, and keep brushing twice a day and cleaning between the "
    "teeth daily.",
    "Marked inflammation. See a dentist or gum specialist soon for assessment and "
    "professional cleaning. Keep brushing gently twice a day even if the gums bleed.",
]

ADVICE_NOTE = "General guidance for a research prototype, not a diagnosis."

DISCLAIMER = "Dentagate · Research prototype · Not a medical device · Results are not a diagnosis"


def advice_for(mgi: int) -> dict:
    """Return ``{mgi, label, advice, advice_note}`` for a 0-4 MGI grade."""
    k = max(0, min(int(mgi), len(GRADE_ADVICE) - 1))
    return {"mgi": k, "label": GRADE_LABELS[k], "advice": GRADE_ADVICE[k], "advice_note": ADVICE_NOTE}


def all_advice() -> dict:
    """Payload matching ``GET /api/advice``."""
    return {
        "note": ADVICE_NOTE,
        "advice": [
            {"mgi": i, "label": GRADE_LABELS[i], "advice": GRADE_ADVICE[i]}
            for i in range(len(GRADE_ADVICE))
        ],
    }

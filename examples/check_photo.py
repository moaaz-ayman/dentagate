"""Minimal example: gate a photo and print the MGI advice."""
from __future__ import annotations

import sys

import dentagate


def main(path: str) -> int:
    result = dentagate.check(path)
    if not result["accepted"]:
        print("Rejected:", ", ".join(result["reasons"]))
        print(result["message"])
        return 1

    grade = result.get("grade")
    if not grade:
        print("Accepted. Grading is unavailable (install dentagate[grader]).")
        return 0

    print(f"Accepted · MGI {grade['mgi']} {grade['label']} ({grade['confidence']:.2f})")
    print(grade["advice"])
    print(grade["advice_note"])
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python check_photo.py photo.jpg")
    raise SystemExit(main(sys.argv[1]))

"""Command-line interface: ``dentagate check photo.jpg``."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from . import __version__
from .advice import all_advice
from .core import check, gate, load_thresholds


def _fmt(result: dict, verbose: bool) -> str:
    if result["accepted"]:
        head = "ACCEPTED"
    else:
        head = "REJECTED (" + ", ".join(result["reasons"]) + ")"
    lines = [head]
    if not result["accepted"] and result.get("message"):
        lines.append("  " + result["message"])
    g = result.get("grade")
    if g:
        lines.append(f"  MGI {g['mgi']} - {g['label']}  (confidence {g['confidence']:.2f})")
        lines.append("  " + g["advice"])
        lines.append("  " + g["advice_note"])
    if verbose:
        lines.append("  features: " + ", ".join(f"{k}={v:.3f}" for k, v in result["features"].items()))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="dentagate", description="Dentagate quality gate and MGI grader")
    ap.add_argument("--version", action="version", version=f"dentagate {__version__}")
    sub = ap.add_subparsers(dest="cmd")

    p_check = sub.add_parser("check", help="check one or more photos")
    p_check.add_argument("images", nargs="+", help="image files")
    p_check.add_argument("--json", action="store_true", help="print raw JSON")
    p_check.add_argument("--no-grade", action="store_true", help="gate only (skip MGI grading)")
    p_check.add_argument("--thresholds", type=Path, default=None, help="custom thresholds.json")
    p_check.add_argument("-v", "--verbose", action="store_true", help="show image features")

    p_gate = sub.add_parser("gate", help="gate only, exit code 0 when accepted")
    p_gate.add_argument("images", nargs="+")
    p_gate.add_argument("--json", action="store_true")
    p_gate.add_argument("--thresholds", type=Path, default=None, help="custom thresholds.json")
    p_gate.add_argument("-v", "--verbose", action="store_true", help="show image features")

    sub.add_parser("advice", help="print the MGI advice table as JSON")
    sub.add_parser("selftest", help="verify the bundled face detector and grader")

    p_widget = sub.add_parser("widget", help="copy the embeddable widget files to a folder")
    p_widget.add_argument("--out", type=Path, default=Path("dentagate-widget"))

    args = ap.parse_args(argv)

    if args.cmd in (None, "selftest"):
        import cv2
        import numpy as np

        from . import grader

        img = np.full((512, 512, 3), 180, dtype=np.uint8)
        ok, reasons, _ = gate(img)
        print(f"gate: ok={ok} reasons={reasons}")
        print(f"face detector: {'available' if cv2.FaceDetectorYN else 'missing'}")
        print(f"grader: {'available' if grader.torch_available() else 'torch not installed'}"
              f" / checkpoint={'present' if grader.DEFAULT_CHECKPOINT.exists() else 'missing'}")
        return 0

    if args.cmd == "advice":
        print(json.dumps(all_advice(), indent=2))
        return 0

    if args.cmd == "widget":
        src = Path(__file__).resolve().parent / "widget"
        dst = Path(args.out)
        dst.mkdir(parents=True, exist_ok=True)
        for f in src.iterdir():
            if f.is_file():
                shutil.copy2(f, dst / f.name)
                print(dst / f.name)
        return 0

    if args.cmd in ("check", "gate"):
        custom = getattr(args, "thresholds", None)
        thr = load_thresholds(custom) if custom else None
        worst = 0
        for path in args.images:
            try:
                result = check(path, grade=(args.cmd == "check" and not getattr(args, "no_grade", False)), thr=thr)
            except Exception as exc:
                print(f"{path}: ERROR {exc}", file=sys.stderr)
                worst = 2
                continue
            if args.json:
                print(json.dumps({"image": str(path), **result}, indent=2))
            else:
                print(f"{path}:")
                print(_fmt(result, getattr(args, "verbose", False)))
            if not result["accepted"]:
                worst = max(worst, 1)
        return worst

    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
